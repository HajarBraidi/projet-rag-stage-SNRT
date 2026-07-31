import os
import uuid
import numpy as np
import librosa
import tensorflow as tf
import tensorflow_hub as hub
from fastapi import FastAPI, UploadFile, File

app = FastAPI()

print("Chargement du modèle YAMNet...")
model = hub.load("https://tfhub.dev/google/yamnet/1")

# Charge la liste des 521 classes AudioSet (fournie avec YAMNet)
class_map_path = model.class_map_path().numpy().decode("utf-8")
class_names = []
with tf.io.gfile.GFile(class_map_path) as f:
    next(f)  # ignore l'en-tête CSV
    for ligne in f:
        class_names.append(ligne.strip().split(",")[2].strip('"'))
print("Modèle prêt !")

# Regroupement simple : classes AudioSet qui comptent comme "parole"
CLASSES_PAROLE = {"Speech", "Male speech, man speaking", "Female speech, woman speaking",
                   "Child speech, kid speaking", "Conversation", "Narration, monologue"}

# Regroupement simple : classes qui comptent comme "musique"
CLASSES_MUSIQUE = {"Music", "Musical instrument", "Singing", "Song", "Guitar",
                    "Piano", "Drum", "Orchestra", "Pop music", "Electronic music"}


def sauvegarder_fichier_temporaire(file: UploadFile) -> str:
    extension = os.path.splitext(file.filename)[1]
    chemin = f"/tmp/{uuid.uuid4().hex}{extension}"
    with open(chemin, "wb") as buffer:
        buffer.write(file.file.read())
    return chemin


def classifier_audio(chemin: str):
    # YAMNet attend un signal mono à 16kHz
    audio, sr = librosa.load(chemin, sr=16000, mono=True)

    scores, embeddings, spectrogram = model(audio)
    scores_moyens = scores.numpy().mean(axis=0)  # moyenne sur toute la durée

    # Top 5 classes détectées, pour transparence/debug
    top_indices = np.argsort(scores_moyens)[::-1][:5]
    top_classes = [
        {"classe": class_names[i], "score": round(float(scores_moyens[i]), 4)}
        for i in top_indices
    ]

    score_parole = sum(scores_moyens[i] for i, nom in enumerate(class_names) if nom in CLASSES_PAROLE)
    score_musique = sum(scores_moyens[i] for i, nom in enumerate(class_names) if nom in CLASSES_MUSIQUE)

    if score_parole >= score_musique:
        route = "whisper"
        type_dominant = "parole"
    else:
        route = "fingerprinting"
        type_dominant = "musique"

    return {
        "type_dominant": type_dominant,
        "route_recommandee": route,
        "score_parole": round(float(score_parole), 4),
        "score_musique": round(float(score_musique), 4),
        "top_classes": top_classes,
    }


@app.get("/health")
async def health():
    return {"status": "ok", "service": "audio-preprocessing"}


@app.post("/classify-audio")
async def classify_audio_endpoint(file: UploadFile = File(...)):
    chemin = sauvegarder_fichier_temporaire(file)
    try:
        return classifier_audio(chemin)
    finally:
        if os.path.exists(chemin):
            os.remove(chemin)