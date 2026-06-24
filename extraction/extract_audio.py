# --- Imports : les outils dont on a besoin ---
import os
import whisper
from pymongo import MongoClient
from dotenv import load_dotenv
from datetime import datetime

# --- Charger les variables du fichier .env ---
load_dotenv()

# --- Connexion à MongoDB ---
client = MongoClient(os.getenv("MONGO_URI"))
db = client[os.getenv("MONGO_DB")]
collection = db["audio_transcriptions"]

# ── Dossier audio ──
AUDIO_FOLDER = "./data/audio"

# ── Chargement du modèle (base = bon compromis) ──
# Changez "base" en "small" si votre PC a 4Go de RAM libre
print("Chargement du modèle Whisper 'base'...")
model = whisper.load_model("base")
print("Modèle prêt !")

def transcrire_audio(fichier_path, langue="fr"):
    """
    langue="fr" pour le français
    langue="en" pour l'anglais
    langue=None pour détection automatique
    """
    print(f"Transcription de : {fichier_path}")

    # Transcrire avec la langue spécifiée
    options = {}
    if langue:
        options["language"] = langue

    resultat = model.transcribe(fichier_path, **options)
    texte = resultat["text"].strip()
    langue_detectee = resultat.get("language", langue)

    if not texte:
        print(f" → Aucun texte détecté")
        return

    print(f" → Langue : {langue_detectee}")
    print(f" → Texte : {texte[:100]}...")

    # Éviter les doublons : supprimer l'ancien si existe
    collection.delete_one({"nom_fichier": os.path.basename(fichier_path)})

    # Sauvegarder dans MongoDB
    doc = {
        "nom_fichier": os.path.basename(fichier_path),
        "chemin": fichier_path,
        "texte": texte,
        "langue": langue_detectee,
        "modele_whisper": "base",
        "date_transcription": datetime.now(),
    }
    collection.insert_one(doc)
    print(f" → Sauvegardé dans MongoDB")

# ── Programme principal ──
if __name__ == "__main__":
    # Changez "fr" par "en" si vos audios sont en anglais
    LANGUE = "en"  # ← votre fichier OSR est en anglais !

    for nom in os.listdir(AUDIO_FOLDER):
        if nom.endswith((".wav",".mp3",".m4a",".ogg",".flac")):
            chemin = os.path.join(AUDIO_FOLDER, nom)
            transcrire_audio(chemin, langue=LANGUE)

    print("\\nTerminé !")

