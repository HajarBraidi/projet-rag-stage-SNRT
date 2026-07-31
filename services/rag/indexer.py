import os
import re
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


SENTENCE_SPLIT_REGEX = re.compile(r'(?<=[\.\!\?؟؛])\s+')

# Plafond ABSOLU appliqué en dernière étape, après tout regroupement.
# Volontairement bas car l'arabe utilise plus de "tokens" par caractère
# que le français/anglais — un texte de 3000 caractères en arabe peut
# dépasser la fenêtre de contexte du modèle d'embedding.
HARD_MAX_CHARS = 700


def split_into_sentences(text):
    """Découpe un texte en phrases, sans dépendance externe."""
    text = text.strip()
    if not text:
        return []
    sentences = SENTENCE_SPLIT_REGEX.split(text)
    return [s.strip() for s in sentences if s.strip()]


def split_by_words(text, max_chars):
    """Découpe un texte par mots, sans jamais dépasser max_chars."""
    words = text.split(" ")
    parts = []
    current = []
    current_len = 0

    for word in words:
        if current_len + len(word) + 1 > max_chars and current:
            parts.append(" ".join(current))
            current = []
            current_len = 0
        current.append(word)
        current_len += len(word) + 1

    if current:
        parts.append(" ".join(current))

    return parts


def enforce_max_length(chunks, max_chars=HARD_MAX_CHARS):
    """
    Passe de sécurité FINALE : quel que soit le chemin emprunté par le
    regroupement de phrases, aucun chunk ne dépasse max_chars en sortie.
    """
    safe_chunks = []
    for chunk in chunks:
        if len(chunk) <= max_chars:
            safe_chunks.append(chunk)
        else:
            safe_chunks.extend(split_by_words(chunk, max_chars))
    return safe_chunks


def split_text(text, chunk_size=500, overlap_sentences=1):
    """
    Découpe un texte en chunks en respectant les frontières de phrases.
    Un plafond dur (HARD_MAX_CHARS) est appliqué en toute fin, pour
    garantir qu'aucun chunk envoyé à l'embedding ne soit trop long —
    y compris pour les transcriptions audio sans ponctuation.
    """
    sentences = split_into_sentences(text)
    if not sentences:
        return []

    chunks = []
    current = []
    current_len = 0

    for sentence in sentences:
        if current_len + len(sentence) > chunk_size and current:
            chunks.append(" ".join(current))
            current = current[-overlap_sentences:] if overlap_sentences else []
            current_len = sum(len(s) for s in current)

        current.append(sentence)
        current_len += len(sentence)

    if current:
        chunks.append(" ".join(current))

    # Garde-fou final : aucun chunk ne sort au-dessus de HARD_MAX_CHARS
    chunks = enforce_max_length(chunks)

    return chunks


def get_embedding(text: str):
    response = requests.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": "nomic-embed-text", "prompt": text},
        timeout=60
    )
    data = response.json()
    if "embedding" not in data:
        print(f"Erreur embedding pour un chunk de {len(text)} caractères : {data}")
        return None
    return data["embedding"]


def index_collection(mongo_collection_name, type_doc):
    coll = db[mongo_collection_name]
    documents = coll.find({})
    count = 0

    for doc in documents:
        texte = doc.get("texte", "") or doc.get("resume", "")
        if not texte.strip():
            continue

        chunks = split_text(texte)
        indexed_chunks = 0

        for i, chunk in enumerate(chunks):
            embedding = get_embedding(chunk)
            if embedding is None:
                continue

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
            indexed_chunks += 1

        count += 1
        print(f"Indexé : {doc.get('nom_fichier')} ({indexed_chunks}/{len(chunks)} chunks)")

    print(f"Total {type_doc} indexés : {count}")


if __name__ == "__main__":
    index_collection("documents", "document")
    index_collection("audio_transcriptions", "audio")
    print("Indexation terminée.")