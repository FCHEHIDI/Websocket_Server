# server.py
# Installer : pip install websockets
# Lancer : python server.py

import asyncio
import websockets
import json
from datetime import datetime
from urllib.parse import urlparse, parse_qs

SECRET_TOKEN = 'SECRET_TOKEN_123'

# Dictionnaire pour stocker les clients connectés avec leurs infos
# Structure: {websocket: {'username': 'Alice'}}
connected_clients = {}


async def handler(websocket):
    """Gestion d'une connexion WebSocket"""
    
    # Étape 1 : Extraire et valider le token depuis query parameters
    # Note: websockets 16.0+ utilise websocket.request.path au lieu de path
    path = websocket.request.path
    parsed = urlparse(path)
    params = parse_qs(parsed.query)
    token = params.get('token', [''])[0]
    username = params.get('username', ['Anonymous'])[0]
    
    # Validation du token
    if token != SECRET_TOKEN:
        print(f"❌ Authentification échouée pour {username} (token invalide)")
        await websocket.close(1008, 'Unauthorized')
        return
    
    # Étape 2 : Connexion validée - ajouter le client à la liste
    connected_clients[websocket] = {'username': username}
    print(f"✅ {username} connecté (total: {len(connected_clients)})")
    
    # Étape 3 : Broadcast notification user_joined
    join_notification = {
        'type': 'user_joined',
        'username': username,
        'timestamp': datetime.utcnow().isoformat() + 'Z'
    }
    await broadcast(json.dumps(join_notification), exclude=websocket) # Exclure l'émetteur
    
    try:
        # Étape 4 : Écouter les messages du client
        async for message in websocket:
            print(f"📩 Message reçu de {username}: {message}")
            data = json.loads(message)
            
            if data['type'] == 'message':
                # Étape 5 : Ajouter timestamp et broadcast à tous les clients
                broadcast_data = {
                    'type': 'message',
                    'username': data['username'],
                    'text': data['text'],
                    'timestamp': datetime.utcnow().isoformat() + 'Z'
                }
                
                # Broadcast à tous les clients connectés
                await broadcast(json.dumps(broadcast_data))
                
    except websockets.ConnectionClosed:
        print(f"❌ Connexion fermée pour {username}")
    finally:
        # Étape 6 : Retirer le client de la liste
        if websocket in connected_clients:
            user_info = connected_clients.pop(websocket)
            username = user_info['username']
            print(f"📉 {username} déconnecté (total: {len(connected_clients)})")
            
            # Broadcast notification user_left
            leave_notification = {
                'type': 'user_left',
                'username': username,
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            }
            await broadcast(json.dumps(leave_notification))


async def broadcast(message, exclude=None):
    """
    Envoie un message à tous les clients connectés
    
    Args:
        message: Message JSON en string à envoyer
        exclude: Websocket à exclure du broadcast (optionnel)
    """
    if connected_clients:
        # Créer une liste de tâches d'envoi
        tasks = []
        for client_ws in connected_clients.keys():
            # Exclure le client spécifié si demandé
            if exclude and client_ws == exclude:
                continue
            tasks.append(client_ws.send(message))
        
        # Envoyer à tous en parallèle
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)


async def main():
    """Démarrer le serveur WebSocket"""
    print("🚀 Serveur WebSocket démarré sur ws://localhost:8080")
    print(f"📝 Token attendu: {SECRET_TOKEN}")
    async with websockets.serve(handler, "0.0.0.0", 8080):
        await asyncio.Future()  # Run forever


if __name__ == "__main__":
    asyncio.run(main())
