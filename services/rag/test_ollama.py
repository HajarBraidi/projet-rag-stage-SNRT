import requests
import time

start = time.time()
r = requests.post(
    'http://snrt-ollama:11434/api/generate',
    json={'model': 'llama3.2:3b', 'prompt': 'Dis bonjour', 'stream': False},
    timeout=300
)
print('Status:', r.status_code)
print('Body:', r.text)
print(f"Durée : {time.time() - start:.1f}s")