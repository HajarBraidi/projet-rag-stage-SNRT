import chromadb
import requests

c = chromadb.HttpClient(host='snrt-chromadb', port=8000)
col = c.get_or_create_collection('snrt_docs')

r = requests.post(
    'http://snrt-ollama:11434/api/embeddings',
    json={'model': 'nomic-embed-text', 'prompt': 'Quel est le risque lie a la frappe nucleaire evoque dans les documents'}
)
embedding = r.json()['embedding']

results = col.query(query_embeddings=[embedding], n_results=20)

for i, (doc, meta, dist) in enumerate(zip(results['documents'][0], results['metadatas'][0], results['distances'][0])):
    marker = ' <-- 052' if meta['nom_fichier'] == '052.txt' else ''
    print(f"{i+1}. {meta['nom_fichier']} (dist={dist:.4f}){marker}")