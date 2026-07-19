import os
import requests

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

SOLR_URL = os.getenv(
    "SOLR_URL",
    "http://solr:8983/solr/snrt_core"
)


class IndexDocument(BaseModel):

    id: str

    nom_fichier: str

    texte: str

    resume: str

    topics: list

    mots_cles: list

    type_doc: str


@app.post("/index")
def indexer(doc: IndexDocument):

    document = {

        "id": doc.id,

        "nom_fichier": doc.nom_fichier,

        "texte": doc.texte[:10000],

        "resume": doc.resume,

        "topics": doc.topics,

        "mots_cles": doc.mots_cles,

        "type_doc": doc.type_doc

    }

    r = requests.post(

        f"{SOLR_URL}/update/json/docs",

        json=document,

        params={

            "commit": "true"

        }

    )

    return {

        "status": r.status_code

    }