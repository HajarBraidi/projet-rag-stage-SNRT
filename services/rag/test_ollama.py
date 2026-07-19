import requests

r = requests.post(
    'http://snrt-ollama:11434/api/generate',
    json={'model': 'llama3.2:3b', 'prompt': 'Dis bonjour', 'stream': False},
    timeout=120
)
print('Status:', r.status_code)
print('Body:', r.text)