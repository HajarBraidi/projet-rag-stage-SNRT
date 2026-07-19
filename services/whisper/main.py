import os
import shutil
import whisper
from fastapi import FastAPI, UploadFile, File

app = FastAPI()

print("Chargement du modèle Whisper...")
model = whisper.load_model("tiny")
print("Modèle prêt !")


def detecter_langue_fichier(nom):
    nom = nom.lower()

    if any(x in nom for x in ["arabic", "arabe", "arab"]):
        return "arabic"

    if any(x in nom for x in ["french", "francais", "fr-"]):
        return "french"

    return None


@app.post("/transcribe")
async def transcrire(file: UploadFile = File(...)):

    chemin = f"/tmp/{file.filename}"

    with open(chemin, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    langue = detecter_langue_fichier(file.filename)

    if langue:
        resultat = model.transcribe(
            chemin,
            language=langue
        )
    else:
        resultat = model.transcribe(chemin)

    os.remove(chemin)

    return {
        "texte": resultat["text"].strip(),
        "langue": resultat.get("language", "inconnu")
    }