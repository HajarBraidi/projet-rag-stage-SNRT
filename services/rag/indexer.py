import os
import requests
from pymongo import MongoClient
import chromadb

MONGO_URI = os.getenv("MONGO_URI", "mongodb://snrt-mongodb:27017")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://snrt-ollama:11434")
CHROMA_HOST = os.getenv("CHROMA_HOST", "snrt-chromadb")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", 8000))

client_mongo = MongoClient(MONGO_URI)
db = client_mongo["snrt"]

client_chroma = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
collection = client_chroma.get_or_create_collection("snrt_docs")


def split_text(text, chunk_size=500, overlap=50):
    """Découpe un texte en chunks avec chevauchement, sans dépendance externe."""
    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start += chunk_size - overlap

    return chunks


def get_embedding(text: str):
    response = requests.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": "nomic-embed-text", "prompt": text}
    )
    return response.json()["embedding"]


def index_collection(mongo_collection_name, type_doc):
    coll = db[mongo_collection_name]
    documents = coll.find({})
    count = 0

    for doc in documents:
        texte = doc.get("texte", "") or doc.get("resume", "")
        if not texte.strip():
            continue

        chunks = split_text(texte)

        for i, chunk in enumerate(chunks):
            embedding = get_embedding(chunk)
            chunk_id = f"{doc['_id']}_{i}"

            collection.add(
                ids=[chunk_id],
                embeddings=[embedding],
                documents=[chunk],
                metadatas=[{
                    "doc_id": str(doc["_id"]),
                    "nom_fichier": doc.get("nom_fichier", ""),
                    "type_doc": type_doc,
                }]
            )
        count += 1
        print(f"Indexé : {doc.get('nom_fichier')} ({len(chunks)} chunks)")

    print(f"Total {type_doc} indexés : {count}")


if __name__ == "__main__":
    index_collection("documents", "document")
    index_collection("audio_transcriptions", "audio")
    print("Indexation terminée.")