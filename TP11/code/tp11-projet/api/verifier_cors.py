"""Quelles pages web ont le droit d'appeler l'API ? (pre-verification CORS d'un navigateur)
Usage : python verifier_cors.py      (l'API doit tourner sur le port 8200 de ce poste)
Ports adaptes a ce poste : API 8200 (8000 est pris), Expo web 8281, Flutter web 8282."""
import requests

for origine in ["http://localhost:8281", "http://localhost:8282", "http://localhost:9999"]:
    r = requests.options("http://localhost:8200/v1/predict", timeout=5, headers={
        "Origin": origine, "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type,x-api-key"})
    autorisee = r.headers.get("access-control-allow-origin") == origine
    print(f"{origine:24} -> {r.status_code}  {'autorisee' if autorisee else 'REFUSEE'}")
