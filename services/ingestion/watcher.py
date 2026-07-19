import os
import time
import requests

from datetime import datetime

from watchdog.observers.polling import PollingObserver
from watchdog.events import FileSystemEventHandler

from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

# -----------------------------
# MongoDB
# -----------------------------

client = MongoClient(os.getenv("MONGO_URI"))
db = client[os.getenv("MONGO_DB")]

# -----------------------------
# URLs des microservices
# -----------------------------

DOCUMENT_SERVICE = os.getenv(
    "DOCUMENT_SERVICE",
    "http://document-service:8000"
)

WHISPER_SERVICE = os.getenv(
    "WHISPER_SERVICE",
    "http://whisper-service:8000"
)

LLM_SERVICE = os.getenv(
    "LLM_SERVICE",
    "http://llm-service:8000"
)

INDEX_SERVICE = os.getenv(
    "INDEX_SERVICE",
    "http://indexation-service:8000"
)

# -----------------------------

AUDIO_EXTS = (
    ".wav",
    ".mp3",
    ".ogg",
    ".m4a",
    ".flac"
)

DOC_EXTS = (
    ".pdf",
    ".docx",
    ".txt",
    ".csv",
    ".xml"
)

def extraire_document(path):

    with open(path, "rb") as f:

        r = requests.post(

            f"{DOCUMENT_SERVICE}/extract",

            files={
                "file": f
            },

            timeout=120

        )

    r.raise_for_status()

    return r.json()


def transcrire_audio(path):

    with open(path, "rb") as f:

        r = requests.post(

            f"{WHISPER_SERVICE}/transcribe",

            files={
                "file": f
            },

            timeout=3600

        )

    r.raise_for_status()

    return r.json()


def analyser(texte, langue):

    r = requests.post(

        f"{LLM_SERVICE}/analyze",

        json={

            "texte": texte,

            "langue": langue

        },

        timeout=700

    )

    r.raise_for_status()

    return r.json()


def indexer(document):

    r = requests.post(

        f"{INDEX_SERVICE}/index",

        json=document,

        timeout=30

    )

    r.raise_for_status()

def traiter_document(chemin):

    nom = os.path.basename(chemin)

    print(f"\nDocument détecté : {nom}")

    try:

        resultat = extraire_document(chemin)

        texte = resultat["texte"]

        langue = resultat["langue"]

        if len(texte.strip()) < 30:
            print("Document vide.")
            return

        analyse = analyser(texte, langue)

        db.documents.delete_one({
            "nom_fichier": nom
        })

        inserted = db.documents.insert_one({

            "nom_fichier": nom,

            "chemin": chemin,

            "type": os.path.splitext(nom)[1],

            "texte": texte,

            "langue": langue,

            "resume": analyse["resume"],

            "topics": analyse["topics"],

            "mots_cles": analyse["mots_cles"],

            "date_ingestion": datetime.now()

        })

        print("MongoDB : OK")

        indexer({

            "id": str(inserted.inserted_id),

            "nom_fichier": nom,

            "texte": texte,

            "resume": analyse["resume"],

            "topics": analyse["topics"],

            "mots_cles": analyse["mots_cles"],

            "type_doc": "document"

        })

        print("Solr : OK")

    except Exception as e:

        print(e)

def traiter_audio(chemin):

    nom = os.path.basename(chemin)

    print(f"\nAudio détecté : {nom}")

    try:

        resultat = transcrire_audio(chemin)

        texte = resultat["texte"]

        langue = resultat["langue"]

        if len(texte.strip()) < 10:
            print("Transcription vide.")
            return

        analyse = analyser(texte, langue)

        db.audio_transcriptions.delete_one({

            "nom_fichier": nom

        })

        inserted = db.audio_transcriptions.insert_one({

            "nom_fichier": nom,

            "chemin": chemin,

            "texte": texte,

            "langue": langue,

            "resume": analyse["resume"],

            "topics": analyse["topics"],

            "mots_cles": analyse["mots_cles"],

            "date_ingestion": datetime.now()

        })

        print("MongoDB : OK")

        indexer({

            "id": str(inserted.inserted_id),

            "nom_fichier": nom,

            "texte": texte,

            "resume": analyse["resume"],

            "topics": analyse["topics"],

            "mots_cles": analyse["mots_cles"],

            "type_doc": "audio"

        })

        print("Solr : OK")

    except Exception as e:

        print(e)

class FileHandler(FileSystemEventHandler):

    def on_created(self, event):

        if event.is_directory:
            return

        chemin = event.src_path

        extension = os.path.splitext(chemin)[1].lower()

        time.sleep(2)

        if extension in DOC_EXTS:
            traiter_document(chemin)

        elif extension in AUDIO_EXTS:
            traiter_audio(chemin)


if __name__ == "__main__":

    dossier = "/app/data"

    print("=" * 50)
    print("SNRT INGESTION SERVICE")
    print("=" * 50)
    print(f"Surveillance de {dossier}")

    observer = PollingObserver()

    observer.schedule(
        FileHandler(),
        dossier,
        recursive=True
    )

    observer.start()

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        observer.stop()

    observer.join()