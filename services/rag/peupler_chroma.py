import os
import requests
from pymongo import MongoClient
import chromadb

MONGO_URI = os.getenv("MONGO_URI", "mongodb://snrt-mongodb:27017")
MONGO_DB = os.getenv("MONGO_DB", "snrt")

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://snrt-ollama:11434")
CHROMA_HOST = os.getenv("CHROMA_HOST", "snrt-chromadb")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", 8000))

TAILLE_CHUNK = 800       # caractères par chunk
CHEVAUCHEMENT = 100      # caractères partagés entre deux chunks consécutifs

client_mongo = MongoClient(MONGO_URI)
db = client_mongo[MONGO_DB]

client_chroma = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
collection = client_chroma.get_or_create_collection("snrt_docs")


def decouper_en_chunks(texte: str, taille=TAILLE_CHUNK, chevauchement=CHEVAUCHEMENT):
    """
    Découpe un texte long en plusieurs segments qui se chevauchent
    légèrement, pour ne perdre aucune information et permettre à la
    recherche sémantique de retrouver précisément le bon passage,
    même dans un document long.
    """
    chunks = []
    debut = 0
    while debut < len(texte):
        fin = debut + taille
        chunks.append(texte[debut:fin])
        debut += taille - chevauchement
    return chunks


def get_embedding(text: str):
    response = requests.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={
            "model": "nomic-embed-text",
            "prompt": text,
            "keep_alive": "30m",
            "options": {"num_ctx": 8192}
        },
        timeout=120
    )
    data = response.json()

    if "embedding" not in data:
        raise Exception(f"Réponse Ollama sans embedding : {data}")

    return data["embedding"]


def peupler_depuis_collection(nom_collection_mongo: str, type_doc: str):
    documents_mongo = list(db[nom_collection_mongo].find({}))
    total = len(documents_mongo)
    print(f"\n{nom_collection_mongo} : {total} document(s) trouvé(s)")

    ids, embeddings, textes, metadonnees = [], [], [], []

    for i, doc in enumerate(documents_mongo, start=1):
        texte = doc.get("texte")

        if not texte or len(texte.strip()) < 10:
            continue

        chunks = decouper_en_chunks(texte.strip())
        doc_id = str(doc["_id"])
        nom_fichier = doc.get("nom_fichier", "")

        for j, chunk in enumerate(chunks):
            try:
                embedding = get_embedding(chunk)
            except Exception as e:
                print(f"  Erreur embedding pour {nom_fichier} (chunk {j}) : {e}")
                continue

            ids.append(f"{doc_id}_chunk{j}")
            embeddings.append(embedding)
            textes.append(chunk)
            metadonnees.append({
                "nom_fichier": nom_fichier,
                "type_doc": type_doc,
                "doc_id": doc_id,
                "chunk_index": j,
            })

        print(f"  [{i}/{total}] {nom_fichier} — {len(chunks)} chunk(s) généré(s)")

    if ids:
        # Insertion par lots de 100 pour éviter une requête HTTP trop volumineuse
        taille_lot = 100
        for k in range(0, len(ids), taille_lot):
            collection.upsert(
                ids=ids[k:k+taille_lot],
                embeddings=embeddings[k:k+taille_lot],
                documents=textes[k:k+taille_lot],
                metadatas=metadonnees[k:k+taille_lot],
            )
        print(f"{len(ids)} chunk(s) inséré(s) dans ChromaDB depuis {nom_collection_mongo}")
    else:
        print(f"Aucun document exploitable dans {nom_collection_mongo}")


if __name__ == "__main__":
    print("=" * 50)
    print("PEUPLEMENT DE CHROMADB DEPUIS MONGODB (avec chunking)")
    print("=" * 50)

    peupler_depuis_collection("documents", "document")
    peupler_depuis_collection("audio_transcriptions", "audio")

    print("\nTerminé.")