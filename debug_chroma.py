import chromadb

c = chromadb.HttpClient(host='snrt-chromadb', port=8000)

print('Collections disponibles:', [col.name for col in c.list_collections()])

col = c.get_or_create_collection('snrt_docs')
print('Nombre total de documents:', col.count())

r = col.get(limit=3, include=['metadatas'])
print('Exemple de métadonnées:')
for m in r['metadatas']:
    print(m)