# projet-rag-stage-SNRT

# SNRT Intelligent Archive

Plateforme intelligente d'indexation et de recherche multimodale avec un moteur RAG, pour les archives documentaires et audio de la SNRT.

Projet réalisé pendant mon stage au département Radio, service Archivage, de la Société Nationale de Radiodiffusion et de Télévision (SNRT), de juin à août 2026.

## Contexte

La SNRT conserve un grand volume d'archives (documents texte et enregistrements audio) en plusieurs langues, notamment en arabe et en français. Retrouver une information précise dans ces archives prend beaucoup de temps.

La plateforme permet de déposer des fichiers, de les traiter automatiquement, puis de les retrouver par recherche plein texte ou en posant une question en langage naturel. Tous les traitements d'IA s'exécutent en local : aucune donnée n'est envoyée vers un service externe, ce qui garantit la confidentialité des archives.

## Fonctionnalités

**Ingestion automatique**
- Détection automatique des nouveaux fichiers déposés dans le répertoire surveillé
- Extraction du texte des documents (PDF, DOCX, TXT, CSV, XML) avec Apache Tika
- Classification des fichiers audio en parole ou musique avec YAMNet
- Transcription de la parole et détection de la langue avec Whisper
- Enrichissement par un modèle de langage local : résumé, thématiques et mots-clés

**Recherche plein texte**
- Recherche dans les documents et les transcriptions audio avec Apache Solr
- Filtres par type de contenu (document ou audio) et par langue
- Résultats avec extrait pertinent, score et métadonnées (résumé, thématiques, mots-clés)

**Assistant conversationnel (RAG)**
- Questions en langage naturel sur le contenu des archives
- Recherche sémantique dans ChromaDB, puis génération de la réponse par le modèle de langage
- Liste des fichiers sources pour chaque réponse
- Le système indique clairement quand il ne trouve pas l'information, au lieu d'inventer une réponse

**Plateforme web**
- Authentification par JWT et mots de passe hachés avec bcrypt
- Historique des recherches et des conversations : consultation, filtrage, suppression, relance en un clic
- Tableau de bord : répartition du corpus par type et par langue, évolution de l'ingestion, statistiques personnelles
- Éditeur : correction manuelle du texte extrait, du résumé, des thématiques et des mots-clés
- Tableau de bord de supervision : état et temps de réponse des 12 services

## Architecture

La plateforme est organisée en microservices. Chaque service a son propre Dockerfile et ses dépendances, et communique avec les autres par API.

| Famille | Services | Rôle |
|---|---|---|
| Extraction | document-service, whisper-service, audio-preprocessing | extraction de texte (Tika), transcription et langue (Whisper), parole ou musique (YAMNet) |
| Enrichissement et indexation | llm-service, indexation-service | résumé, thématiques, mots-clés ; indexation dans Solr |
| Restitution | api, rag | recherche plein texte, authentification, historique ; recherche sémantique et réponses |
| Orchestration | ingestion | surveillance du répertoire et enchaînement des traitements |
| Interface | frontend | application web React |

Briques partagées : MongoDB (stockage), Apache Solr (index plein texte), ChromaDB (index vectoriel), Ollama (modèles de langage et d'embedding), Apache Tika.

### Parcours d'un fichier audio

1. Le service `ingestion` détecte le nouveau fichier.
2. `audio-preprocessing` détermine s'il s'agit de parole ou de musique.
3. Pour la parole, `whisper-service` produit la transcription et détecte la langue.
4. `llm-service` génère le résumé, les thématiques et les mots-clés.
5. Les informations sont enregistrées dans MongoDB, indexées dans Solr, puis découpées en fragments et vectorisées dans ChromaDB.

## Technologies

- **Backend** : Python, FastAPI
- **Frontend** : React, Vite, servi par nginx
- **Bases de données** : MongoDB, Apache Solr, ChromaDB
- **IA** : Whisper (variante tiny), YAMNet, Ollama avec llama3.2:3b et qwen2.5:0.5b, embeddings nomic-embed-text
- **Extraction** : Apache Tika
- **DevOps** : Docker et Docker Compose avec contrôles de santé (healthchecks), intégration continue avec GitHub Actions, Git

## Intégration continue

Le pipeline GitHub Actions se lance à chaque envoi de code et vérifie :

- la syntaxe de tous les fichiers Python ;
- la compilation du frontend React ;
- la construction de l'image Docker de chacun des 9 microservices.

## Lancer le projet

Prérequis : Docker et Docker Compose. Prévoir assez de mémoire pour les modèles d'IA.

```bash
git clone https://github.com/HajarBraidi/projet-rag-stage-SNRT.git
cd projet-rag-stage-SNRT
docker compose up -d --build
```

Télécharger ensuite les modèles dans Ollama (le nom du service `ollama` doit correspondre à celui du fichier `docker-compose.yml`) :

```bash
docker compose exec ollama ollama pull llama3.2:3b
docker compose exec ollama ollama pull nomic-embed-text
```

Vérifier l'état des services :

```bash
docker compose ps
```

## Pistes d'amélioration

- Utiliser une variante plus précise de Whisper (base ou small)
- Ajouter des rôles avec des droits différents pour la supervision et la modération
- Comparer avec des frameworks RAG comme LangChain ou LlamaIndex

## Auteure

Hajar Braidi, élève ingénieure à l'ENSIAS

Encadrant SNRT : Nabil Nait Serhane. Encadrant académique : Pr. Taoufik Rachad.
