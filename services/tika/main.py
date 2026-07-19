import os
import shutil
import requests
import langdetect

from fastapi import FastAPI, UploadFile, File

app = FastAPI()

TIKA_URL = os.getenv(
    "TIKA_URL",
    "http://tika:9998"
)


def detecter_langue(texte):

    try:
        langue = langdetect.detect(texte[:500])

        if langue in ["fr", "ar"]:
            return langue

        return "autre"

    except:
        return "inconnu"


@app.post("/extract")
async def extract(file: UploadFile = File(...)):

    chemin = f"/tmp/{file.filename}"

    with open(chemin, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    with open(chemin, "rb") as f:

        r = requests.put(
            f"{TIKA_URL}/tika",
            data=f,
            headers={
                "Accept": "text/plain"
            }
        )

    os.remove(chemin)

    texte = r.text.strip()

    return {

        "texte": texte,

        "langue": detecter_langue(texte)

    }