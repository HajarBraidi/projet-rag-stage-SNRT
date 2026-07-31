import os
import shutil
import uuid
import whisper
from fastapi import FastAPI, UploadFile, File

app = FastAPI()

MODEL_SIZE = os.getenv("WHISPER_MODEL_SIZE", "tiny")

print(f"Chargement du modèle Whisper ({MODEL_SIZE})...")
model = whisper.load_model(MODEL_SIZE)
print("Modèle prêt !")


def detecter_langue_rapide(chemin):
    """
    Détection de langue rapide et fiable, basée sur l'audio lui-même
    (30 premières secondes), pas sur le nom du fichier.
    Beaucoup plus fiable que l'ancienne heuristique par nom de fichier.
    """
    audio = whisper.load_audio(chemin)
    audio = whisper.pad_or_trim(audio)
    mel = whisper.log_mel_spectrogram(audio, n_mels=model.dims.n_mels).to(model.device)

    _, probs = model.detect_language(mel)
    langue_detectee = max(probs, key=probs.get)
    confiance = probs[langue_detectee]

    return langue_detectee, confiance


def sauvegarder_fichier_temporaire(file: UploadFile) -> str:
    """
    Sauvegarde le fichier uploadé sous un nom unique (évite toute
    collision si deux requêtes arrivent avec le même nom de fichier).
    """
    extension = os.path.splitext(file.filename)[1]
    chemin = f"/tmp/{uuid.uuid4().hex}{extension}"

    with open(chemin, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return chemin


@app.get("/health")
async def health():
    return {"status": "ok", "service": "whisper-service", "model": MODEL_SIZE}


@app.post("/detect-language")
async def detecter_langue_endpoint(file: UploadFile = File(...)):
    """
    Endpoint dédié : détecte la langue d'un audio SANS le transcrire
    entièrement. Rapide, utile pour des décisions de routage dans le
    pipeline (ex: choisir le bon modèle, ou décider si un traitement
    spécifique est nécessaire) sans payer le coût d'une transcription
    complète.
    """
    chemin = sauvegarder_fichier_temporaire(file)

    try:
        langue, confiance = detecter_langue_rapide(chemin)

        return {
            "langue": langue,
            "confiance": round(confiance, 3)
        }
    finally:
        if os.path.exists(chemin):
            os.remove(chemin)


@app.post("/transcribe")
async def transcrire(file: UploadFile = File(...)):
    chemin = sauvegarder_fichier_temporaire(file)

    try:
        # Détection de langue fiable, basée sur l'audio (pas le nom de fichier)
        langue_detectee, confiance = detecter_langue_rapide(chemin)

        # On force la langue détectée seulement si la confiance est suffisante,
        # sinon on laisse Whisper décider librement pendant la transcription
        langue_a_utiliser = langue_detectee if confiance > 0.5 else None

        resultat = model.transcribe(
            chemin,
            language=langue_a_utiliser
        )

        # On garde les segments avec timestamps — nécessaires pour le futur
        # lecteur audio synchronisé (texte qui défile avec le son)
        segments = [
            {
                "start": round(seg["start"], 2),
                "end": round(seg["end"], 2),
                "texte": seg["text"].strip()
            }
            for seg in resultat.get("segments", [])
        ]

        return {
            "texte": resultat["text"].strip(),
            "langue": resultat.get("language", "inconnu"),
            "langue_confiance": round(confiance, 3),
            "segments": segments
        }
    finally:
        if os.path.exists(chemin):
            os.remove(chemin)