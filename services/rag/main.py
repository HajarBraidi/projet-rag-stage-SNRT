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
    top_k: int = 5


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
    timeout=300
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

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=req.top_k
    )

    chunks = results["documents"][0]
    sources = results["metadatas"][0]

    if not chunks:
        return {"answer": "Aucune information trouvée dans la base.", "sources": []}

    answer = generate_answer(req.question, chunks)

    return {
        "answer": answer,
        "sources": sources
    }