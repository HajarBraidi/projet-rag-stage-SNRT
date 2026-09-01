import os
import requests
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import chromadb

app = FastAPI(title="SNRT RAG Chat API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://snrt-ollama:11434")
CHROMA_HOST = os.getenv("CHROMA_HOST", "snrt-chromadb")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", 8000))

client_chroma = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
collection = client_chroma.get_or_create_collection("snrt_docs")


class ChatRequest(BaseModel):
    question: str
    top_k: int = 3


def get_embedding(text: str):
    response = requests.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": "nomic-embed-text", "prompt": text, "keep_alive": "30m"},
        timeout=60
    )
    return response.json()["embedding"]

def generate_answer(question: str, context_chunks: list):
    context = "\n\n---\n\n".join(context_chunks)

    prompt = f"""Tu es un assistant qui répond aux questions en te basant UNIQUEMENT sur le contexte fourni ci-dessous, extrait de la base documentaire SNRT.
Si l'information n'est pas dans le contexte, dis clairement que tu ne sais pas — n'invente rien.

Contexte :
{context}

Question : {question}

Réponse :"""

    response = requests.post(
    f"{OLLAMA_URL}/api/generate",
    json={
        "model": "llama3.2:3b",
        "prompt": prompt,
        "stream": False,
        "keep_alive": "30m"
    },
    timeout=600
)

    data = response.json()

    if "response" not in data:
        print(f"Erreur Ollama : {data}")
        return f"Erreur lors de la génération : {data.get('error', 'erreur inconnue')}"

    return data["response"]

@app.get("/health")
def health():
    return {"status": "ok", "service": "SNRT RAG Chat API"}


@app.post("/chat")
def chat(req: ChatRequest):
    query_embedding = get_embedding(req.question)

    # On demande davantage de résultats que top_k, car plusieurs chunks
    # peuvent provenir du même document (chunking) — on veut ensuite ne
    # garder que des documents distincts.
    n_candidats = req.top_k * 4

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_candidats
    )

    candidats_documents = results["documents"][0]
    candidats_metadonnees = results["metadatas"][0]

    # Déduplication : on ne garde qu'un seul chunk par document source
    # (le premier rencontré = le plus pertinent, car ChromaDB trie déjà
    # par similarité décroissante), jusqu'à obtenir top_k documents uniques.
    chunks = []
    sources = []
    doc_ids_vus = set()

    for chunk_texte, metadata in zip(candidats_documents, candidats_metadonnees):
        doc_id = metadata.get("doc_id")

        if doc_id in doc_ids_vus:
            continue

        doc_ids_vus.add(doc_id)
        chunks.append(chunk_texte)
        sources.append(metadata)

        if len(chunks) >= req.top_k:
            break

    if not chunks:
        return {"answer": "Aucune information trouvée dans la base.", "sources": []}

    answer = generate_answer(req.question, chunks)

    return {
        "answer": answer,
        "sources": sources
    }