import os
import json
import requests

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://ollama:11434"
)

MODEL = os.getenv(
    "OLLAMA_MODEL",
    "llama3.2:3b"
)


class AnalyseRequest(BaseModel):
    texte: str
    langue: str = "fr"


@app.post("/analyze")
def analyze(req: AnalyseRequest):

    if req.langue in ["ar", "arabic"]:

        prompt = f"""
Analyse ce document.

Réponds UNIQUEMENT en JSON.

{{
"resume":"...",
"topics":["...","...","..."],
"mots_cles":["...","...","...","...","..."],
"langue":"ar"
}}

Document :

{req.texte[:4000]}
"""

    else:

        prompt = f"""
Analyse ce document.

Réponds UNIQUEMENT en JSON.

{{
"resume":"...",
"topics":["...","...","..."],
"mots_cles":["...","...","...","...","..."],
"langue":"fr"
}}

Document :

{req.texte[:4000]}
"""

    r = requests.post(

        f"{OLLAMA_URL}/api/generate",

        json={

            "model": MODEL,

            "prompt": prompt,

            "stream": False,

            "format": "json"

        },

        timeout=600

    )

    return json.loads(
        r.json()["response"]
    )