"""Faux serveur qui accepte les connexions mais ne repond jamais : sert a tester le delai d'attente.
Port 8298 sur ce poste (8998 dans la fiche)."""
import socket

s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("127.0.0.1", 8298))
s.listen()
s.settimeout(1)                                           # pour que Ctrl+C marche aussi sous Windows
print("serveur muet sur le port 8298 (Ctrl+C pour arreter)", flush=True)
connexions = []
while True:
    try:
        connexions.append(s.accept()[0])                  # on garde la connexion ouverte, sans repondre
    except TimeoutError:
        pass
