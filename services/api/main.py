import os
import requests
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from bson import ObjectId
from typing import Optional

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