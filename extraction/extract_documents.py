# ── Imports : on charge les outils dont on a besoin ──
import os
from tika import parser
from pymongo import MongoClient
from dotenv import load_dotenv
from datetime import datetime

# ── Charger les variables du fichier .env ──
load_dotenv()

# ── Connexion à MongoDB ──
client = MongoClient(os.getenv("MONGO_URI"))
db = client[os.getenv("MONGO_DB")]
collection = db["documents"]

# ── Dossier contenant vos fichiers ──
DOCS_FOLDER = "./data/documents"

def extraire_et_sauvegarder(fichier_path):
	# Tika extrait le texte du fichier
    resultat = parser.from_file(fichier_path)
    texte = resultat.get("content", "")
    metadata = resultat.get("metadata", {})

    if not texte:
        print(f"Fichier vide ou illisible : {fichier_path}")
        return
	
# On crée un "document" à sauvegarder dans MongoDB
    document = {
        "nom_fichier": os.path.basename(fichier_path),
        "chemin": fichier_path,
        "texte": texte.strip(),
        "type": metadata.get("Content-Type", "inconnu"),
        "date_extraction": datetime.now(),
    }
	
# Sauvegarder dans MongoDB
    collection.insert_one(document)
    print(f"Sauvegardé : {os.path.basename(fichier_path)}")



# ── Programme principal ──
if __name__ == "__main__":
    print("Démarrage de l'extraction...")
    for nom in os.listdir(DOCS_FOLDER):
        chemin = os.path.join(DOCS_FOLDER, nom)
        if nom.endswith((".pdf",".docx",".csv",".txt")):
            extraire_et_sauvegarder(chemin)
    print("Terminé !")



	