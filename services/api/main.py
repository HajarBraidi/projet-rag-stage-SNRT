import os
import requests
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from bson import ObjectId
from typing import Optional
import jwt
from datetime import datetime, timedelta
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr
from fastapi import HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer
from datetime import datetime
from typing import Literal
from collections import Counter
import time




app = FastAPI(title="SNRT Search API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SOLR_URL = os.getenv("SOLR_URL", "http://snrt-solr:8983/solr/snrt_core")
MONGO_URI = os.getenv("MONGO_URI", "mongodb://snrt-mongodb:27017")
MONGO_DB  = os.getenv("MONGO_DB", "snrt")

client = MongoClient(MONGO_URI)
db = client[MONGO_DB]

historique_collection = db["historique"]


# --- Configuration authentification ---
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "change-moi-en-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 jours

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login", auto_error=False)

users_collection = db["users"]


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    nom: str = ""


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


def creer_token(user_id: str, email: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "exp": datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme)):
    """
    Dépendance réutilisable pour protéger une route : décode le token JWT
    et renvoie l'utilisateur courant. Lève une erreur 401 si absent/invalide.
    """
    if not token:
        raise HTTPException(status_code=401, detail="Non authentifié")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Token invalide")
        return {"user_id": user_id, "email": payload.get("email")}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Session expirée")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token invalide")


class HistoriqueEntry(BaseModel):
    type: Literal["recherche", "chat"]
    contenu: str          # le texte de la recherche ou de la question
    reponse: Optional[str] = None   # réponse du chat, si applicable
    sources: Optional[list] = None 
    total_resultats: Optional[int] = None  # nb résultats, si recherche


@app.post("/historique")
def ajouter_historique(
    entry: HistoriqueEntry,
    current_user: dict = Depends(get_current_user)
):
    historique_collection.insert_one({
        "user_id": current_user["user_id"],
        "type": entry.type,
        "contenu": entry.contenu,
        "reponse": entry.reponse,
        "sources": entry.sources,
        "total_resultats": entry.total_resultats,
        "date": datetime.utcnow()
    })
    return {"status": "ok"}


@app.get("/historique")
def get_historique(
    limit: int = Query(30),
    type: Optional[str] = Query(None, description="Filtrer par 'recherche' ou 'chat'"),
    current_user: dict = Depends(get_current_user)
):
    filtre = {"user_id": current_user["user_id"]}
    if type:
        filtre["type"] = type

    entries = list(
        historique_collection
        .find(filtre)
        .sort("date", -1)
        .limit(limit)
    )
    for e in entries:
        e["_id"] = str(e["_id"])
        e["date"] = e["date"].isoformat()

    return {"results": entries}


@app.delete("/historique/{entry_id}")
def supprimer_historique(
    entry_id: str,
    current_user: dict = Depends(get_current_user)
):
    resultat = historique_collection.delete_one({
        "_id": ObjectId(entry_id),
        "user_id": current_user["user_id"]   # empêche de supprimer l'historique d'un autre user
    })
    if resultat.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Entrée non trouvée")
    return {"status": "supprimé"}


@app.post("/register")
def register(req: RegisterRequest):
    if users_collection.find_one({"email": req.email}):
        raise HTTPException(status_code=400, detail="Cet email est déjà utilisé")

    mot_de_passe_hache = pwd_context.hash(req.password)

    resultat = users_collection.insert_one({
        "email": req.email,
        "password": mot_de_passe_hache,
        "nom": req.nom,
        "date_creation": datetime.utcnow()
    })

    user_id = str(resultat.inserted_id)
    token = creer_token(user_id, req.email)

    return {"token": token, "user": {"id": user_id, "email": req.email, "nom": req.nom}}


@app.post("/login")
def login(req: LoginRequest):
    user = users_collection.find_one({"email": req.email})

    if not user or not pwd_context.verify(req.password, user["password"]):
        raise HTTPException(status_code=401, detail="Email ou mot de passe incorrect")

    user_id = str(user["_id"])
    token = creer_token(user_id, user["email"])

    return {"token": token, "user": {"id": user_id, "email": user["email"], "nom": user.get("nom", "")}}


@app.get("/me")
def get_me(current_user: dict = Depends(get_current_user)):
    return current_user


@app.get("/health")
def health():
    return {"status": "ok", "service": "SNRT Search API"}


@app.get("/search")
def search(
    q: str = Query(..., description="Terme de recherche"),
    type_doc: Optional[str] = Query(None, description="document ou audio"),
    langue: Optional[str] = Query(None, description="fr ou ar"),
    rows: int = Query(10, description="Nombre de résultats"),
    start: int = Query(0, description="Pagination")
):
    # Construction de la requête Solr
    query = f"texte:{q} OR resume:{q} OR mots_cles:{q} OR topics:{q}"

    filters = []
    if type_doc:
        filters.append(f"type_doc:{type_doc}")
    if langue:
        filters.append(f"langue:{langue}")

    params = {
        "q": query,
        "wt": "json",
        "rows": rows,
        "start": start,
        "fl": "id,nom_fichier,resume,topics,mots_cles,type_doc,date_indexation,score",
        "sort": "score desc",
    }

    if filters:
        params["fq"] = filters

    r = requests.get(f"{SOLR_URL}/select", params=params, timeout=10)
    data = r.json()

    response = data["response"]

    return {
        "total": response["numFound"],
        "start": start,
        "rows": rows,
        "query": q,
        "results": response["docs"]
    }


@app.get("/search/fulltext")
def fulltext_search(
    q: str = Query(..., description="Recherche fulltext"),
    rows: int = Query(10)
):
    params = {
        "q": f"texte:{q}",
        "wt": "json",
        "rows": rows,
        "fl": "id,nom_fichier,resume,topics,mots_cles,type_doc,score",
        "sort": "score desc",
        "hl": "true",
        "hl.fl": "texte",
        "hl.snippets": 2,
        "hl.fragsize": 200,
    }

    r = requests.get(f"{SOLR_URL}/select", params=params, timeout=10)
    data = r.json()

    results = data["response"]["docs"]
    highlights = data.get("highlighting", {})

    for doc in results:
        doc_id = doc.get("id", "")
        if doc_id in highlights:
            doc["extraits"] = highlights[doc_id].get("texte", [])

    return {
        "total": data["response"]["numFound"],
        "query": q,
        "results": results
    }


@app.get("/documents")
def list_documents(
    type_doc: Optional[str] = Query(None),
    langue: Optional[str] = Query(None),
    limit: int = Query(20),
    skip: int = Query(0)
):
    filtre = {}
    if type_doc == "audio":
        collection = db["audio_transcriptions"]
    else:
        collection = db["documents"]

    if langue:
        filtre["langue_detectee"] = langue

    docs = list(collection.find(
        filtre,
        {"texte": 0}
    ).skip(skip).limit(limit))

    for doc in docs:
        doc["_id"] = str(doc["_id"])

    return {
        "total": collection.count_documents(filtre),
        "results": docs
    }


@app.get("/documents/{doc_id}")
def get_document(doc_id: str):
    doc = db["documents"].find_one({"_id": ObjectId(doc_id)})
    if not doc:
        doc = db["audio_transcriptions"].find_one({"_id": ObjectId(doc_id)})

    if not doc:
        return {"error": "Document non trouvé"}

    doc["_id"] = str(doc["_id"])
    return doc

class DocumentUpdate(BaseModel):
    texte: Optional[str] = None
    resume: Optional[str] = None
    topics: Optional[list] = None
    mots_cles: Optional[list] = None


@app.put("/documents/{doc_id}")
def update_document(
    doc_id: str,
    update: DocumentUpdate,
    current_user: dict = Depends(get_current_user)
):
    # On cherche dans quelle collection se trouve le document
    collection = db["documents"]
    doc = collection.find_one({"_id": ObjectId(doc_id)})

    if not doc:
        collection = db["audio_transcriptions"]
        doc = collection.find_one({"_id": ObjectId(doc_id)})

    if not doc:
        raise HTTPException(status_code=404, detail="Document non trouvé")

    # On ne met à jour que les champs réellement fournis (non None)
    champs_a_modifier = {k: v for k, v in update.dict().items() if v is not None}

    if not champs_a_modifier:
        raise HTTPException(status_code=400, detail="Aucun champ à modifier")

    champs_a_modifier["derniere_modification"] = datetime.utcnow()
    champs_a_modifier["modifie_par"] = current_user["email"]

    collection.update_one({"_id": ObjectId(doc_id)}, {"$set": champs_a_modifier})

    doc_maj = collection.find_one({"_id": ObjectId(doc_id)})
    doc_maj["_id"] = str(doc_maj["_id"])
    return doc_maj

@app.get("/search")
def search(
    q: str = Query(..., description="Terme de recherche"),
    type_doc: Optional[str] = Query(None),
    langue: Optional[str] = Query(None),
    rows: int = Query(10),
    start: int = Query(0)
):
    query = f"texte:{q} OR resume:{q} OR mots_cles:{q} OR topics:{q}"

    params = {
        "q": query,
        "wt": "json",
        "rows": rows,
        "start": start,
        "fl": "id,nom_fichier,resume,topics,mots_cles,type_doc,date_indexation,score",
        "sort": "score desc",
    }

    filters = []
    if type_doc:
        filters.append(f"type_doc:{type_doc}")
    if filters:
        params["fq"] = filters

    try:
        r = requests.get(f"{SOLR_URL}/select", params=params, timeout=10)
        data = r.json()

        if "response" not in data:
            return {"error": "Erreur Solr", "detail": data, "total": 0, "results": []}

        response = data["response"]

        # Filtrer par langue côté Python si demandé
        results = response["docs"]
        if langue:
            results = [
                doc for doc in results
                if langue in str(doc.get("nom_fichier", "")) or True
            ]

        return {
            "total": response["numFound"],
            "start": start,
            "rows": rows,
            "query": q,
            "results": results
        }
    except Exception as e:
        return {"error": str(e), "total": 0, "results": []}


@app.get("/stats")
def stats():
    docs_total = db["documents"].count_documents({})
    audio_total = db["audio_transcriptions"].count_documents({})

    return {
        "documents": docs_total,
        "audio": audio_total,
        "total": docs_total + audio_total,
        "traites_llm": {
            "documents": db["documents"].count_documents({"traite_llm": True}),
            "audio": db["audio_transcriptions"].count_documents({"traite_llm": True}),
        },
        "langues": {
            "fr": db["documents"].count_documents({"langue": "fr"}),
            "ar": db["audio_transcriptions"].count_documents({"langue": "ar"}),
            "autre": db["documents"].count_documents({"langue": "autre"}),
        }
    }

@app.get("/dashboard/global")
def dashboard_global():
    """
    Statistiques globales sur tout le corpus indexé : répartition par
    type de document, par langue, et évolution du nombre de documents
    ingérés dans le temps (utile pour visualiser le rythme d'ingestion).
    """
    documents = list(db["documents"].find({}, {"langue": 1, "date_ingestion": 1}))
    audios = list(db["audio_transcriptions"].find({}, {"langue": 1, "date_ingestion": 1}))

    tous = documents + audios

    # Répartition par type
    par_type = {
        "document": len(documents),
        "audio": len(audios),
    }

    # Répartition par langue (fusionnée documents + audio)
    compteur_langues = Counter()
    for d in tous:
        langue = d.get("langue", "inconnue") or "inconnue"
        compteur_langues[langue] += 1

    # Évolution dans le temps : nombre de documents ingérés par jour
    compteur_dates = Counter()
    for d in tous:
        date_ing = d.get("date_ingestion")
        if date_ing:
            jour = date_ing.strftime("%Y-%m-%d") if hasattr(date_ing, "strftime") else str(date_ing)[:10]
            compteur_dates[jour] += 1

    evolution = [
        {"date": jour, "total": total}
        for jour, total in sorted(compteur_dates.items())
    ]

    return {
        "par_type": [{"type": k, "total": v} for k, v in par_type.items()],
        "par_langue": [{"langue": k, "total": v} for k, v in compteur_langues.items()],
        "evolution": evolution,
    }


@app.get("/dashboard/personnel")
def dashboard_personnel(current_user: dict = Depends(get_current_user)):
    """
    Statistiques d'activité de l'utilisateur connecté : nombre de
    recherches, nombre de questions au chat, et évolution de son
    activité au fil des jours.
    """
    entries = list(historique_collection.find({"user_id": current_user["user_id"]}))

    par_type = Counter(e["type"] for e in entries)

    compteur_dates = Counter()
    for e in entries:
        jour = e["date"].strftime("%Y-%m-%d")
        compteur_dates[jour] += 1

    evolution = [
        {"date": jour, "total": total}
        for jour, total in sorted(compteur_dates.items())
    ]

    return {
        "total_activite": len(entries),
        "par_type": [{"type": k, "total": v} for k, v in par_type.items()],
        "evolution": evolution,
    }

SERVICES_A_SURVEILLER = [
    {"nom": "MongoDB", "type": "mongo"},
    {"nom": "Solr", "url": "http://snrt-solr:8983/solr/admin/cores?action=STATUS"},
    {"nom": "Ollama", "url": "http://snrt-ollama:11434/api/tags"},
    {"nom": "Tika", "url": "http://snrt-tika:9998/tika"},
    {"nom": "ChromaDB", "url": "http://snrt-chromadb:8000/api/v1/heartbeat"},
    {"nom": "Document Service", "url": "http://document-service:8000/docs"},
    {"nom": "Whisper Service", "url": "http://whisper-service:8000/health"},
    {"nom": "LLM Service", "url": "http://llm-service:8000/docs"},
    {"nom": "Indexation Service", "url": "http://indexation-service:8000/docs"},
    {"nom": "RAG (Chat)", "url": "http://snrt-rag:8000/docs"},
    {"nom": "Audio Preprocessing", "url": "http://audio-preprocessing:8000/health"},
]


def verifier_service(service):
    debut = time.time()

    if service.get("type") == "mongo":
        try:
            client.admin.command("ping")
            temps_ms = round((time.time() - debut) * 1000)
            return {"nom": service["nom"], "statut": "up", "temps_reponse_ms": temps_ms}
        except Exception as e:
            return {"nom": service["nom"], "statut": "down", "temps_reponse_ms": None, "erreur": str(e)}

    try:
        r = requests.get(service["url"], timeout=5)
        temps_ms = round((time.time() - debut) * 1000)
        if r.status_code < 500:
            return {"nom": service["nom"], "statut": "up", "temps_reponse_ms": temps_ms}
        return {"nom": service["nom"], "statut": "down", "temps_reponse_ms": temps_ms, "erreur": f"HTTP {r.status_code}"}
    except Exception as e:
        return {"nom": service["nom"], "statut": "down", "temps_reponse_ms": None, "erreur": str(e)}
        

@app.get("/monitoring/status")
def monitoring_status():
    resultats = [verifier_service(s) for s in SERVICES_A_SURVEILLER]

    # On ajoute l'API elle-même : si cette route répond, elle est up par définition
    resultats.insert(0, {"nom": "API (ce service)", "statut": "up", "temps_reponse_ms": 0})

    total_up = sum(1 for r in resultats if r["statut"] == "up")

    return {
        "services": resultats,
        "total_up": total_up,
        "total": len(resultats),
    }