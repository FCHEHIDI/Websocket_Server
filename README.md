# 💬 Serveur WebSocket Chat - Python

Serveur de chat en temps réel avec WebSocket et authentification par token (exercice post-cours 2).

<p align="center">
  <img src="./assets/burtonchatsession.gif" alt="Demo" width="800">
</p>

## 🎯 Objectif

Implémenter un chat public avec WebSocket et authentification par token au handshake, permettant à tous les utilisateurs connectés de communiquer en temps réel.

## ✨ Fonctionnalités

✅ **Authentification par token** : Validation du token `SECRET_TOKEN_123` au handshake  
✅ **Chat public** : Tous les utilisateurs connectés voient tous les messages  
✅ **Broadcast en temps réel** : Messages diffusés instantanément à tous les clients  
✅ **Timestamps serveur** : Format ISO 8601 ajouté côté serveur  
✅ **Notifications** : `user_joined` et `user_left` pour chaque connexion/déconnexion  
✅ **Gestion des usernames** : Stockage et affichage des pseudos  
✅ **Gestion d'erreurs** : Fermeture propre avec code 1008 si token invalide

## 📋 Prérequis

- Python 3.11+
- Navigateur web moderne (Chrome, Firefox, Edge)

## 🚀 Installation et Lancement

### 1. Installer les dépendances

```bash
# Avec pip
pip install -r requirements.txt

# OU avec l'environnement virtuel actuel
python -m pip install websockets
```

### 2. Démarrer le serveur

```bash
python server.py
```

Le serveur démarre sur `ws://localhost:8080` 🎉

```
🚀 Serveur WebSocket démarré sur ws://localhost:8080
📝 Token attendu: SECRET_TOKEN_123
```

### 3. Utiliser le client

1. Ouvrir `chat.html` dans votre navigateur (double-clic)
2. Entrer votre pseudo
3. Entrer le token : `SECRET_TOKEN_123`
4. Cliquer sur "Se connecter"
5. Commencer à chatter !

## 🧪 Test Multi-Clients

## 🧪 Test Multi-Clients

Pour tester le broadcast en temps réel :

1. Ouvrir **2-3 onglets/fenêtres** du navigateur
2. Se connecter avec des **pseudos différents** dans chaque onglet
3. Envoyer des messages depuis différents clients
4. Observer que tous les clients reçoivent les messages **instantanément** ! ⚡

**Console serveur** : Vous verrez les connexions, messages et déconnexions en direct

```
✅ Alice connecté (total: 1)
✅ Bob connecté (total: 2)
📩 Message reçu de Alice: {"type":"message","username":"Alice","text":"Salut tout le monde!"}
📩 Message reçu de Bob: {"type":"message","username":"Bob","text":"Hey Alice!"}
📉 Alice déconnecté (total: 1)
```

## 📡 Format des Messages WebSocket

### Client → Serveur (envoi message)

```json
{
    "type": "message",
    "username": "Alice",
    "text": "Hello everyone!"
}
```

### Serveur → Clients (broadcast message)

```json
{
    "type": "message",
    "username": "Alice",
    "text": "Hello everyone!",
    "timestamp": "2026-01-20T14:30:00Z"
}
```

### Serveur → Clients (notification connexion)

```json
{
    "type": "user_joined",
    "username": "Alice",
    "timestamp": "2026-01-20T14:30:00Z"
}
```

### Serveur → Clients (notification déconnexion)

```json
{
    "type": "user_left",
    "username": "Alice",
    "timestamp": "2026-01-20T14:30:00Z"
}
```

## 🔐 Validation du Token

- **Token valide** (`SECRET_TOKEN_123`) : ✅ Connexion acceptée
- **Token invalide** : ❌ Connexion fermée avec code **1008 (Policy Violation)**

Le client affiche automatiquement une erreur "Authentification échouée : token invalide"

## 🏗️ Architecture Technique

### Gestion de l'authentification

```python
# Extraction du token depuis les query parameters
parsed = urlparse(path)
params = parse_qs(parsed.query)
token = params.get('token', [''])[0]

# Validation
if token != SECRET_TOKEN:
    await websocket.close(1008, 'Unauthorized')
    return
```

### Broadcast optimisé avec `asyncio.gather()`

Le serveur utilise `asyncio.gather()` pour envoyer les messages à tous les clients **en parallèle** (non séquentiellement), garantissant des performances optimales même avec de nombreux clients :

```python
async def broadcast(message, exclude=None):
    tasks = []
    for client_ws in connected_clients.keys():
        if exclude and client_ws == exclude:
            continue  # Exclure l'émetteur si demandé
        tasks.append(client_ws.send(message))
    
    # Envoi parallèle à tous les clients
    await asyncio.gather(*tasks, return_exceptions=True)
```

**Pourquoi c'est important ?**
- Sans `gather()` : Envoi séquentiel → 100 clients = 100 envois successifs (LENT ❌)
- Avec `gather()` : Envoi parallèle → 100 clients = tous envoyés simultanément (RAPIDE ✅)

### Paramètre `exclude` pour les notifications

Lors de `user_joined`, le paramètre `exclude=websocket` évite d'envoyer la notification à l'utilisateur qui vient de se connecter (il le sait déjà !). Les messages normaux sont broadcast à **tous** les clients, y compris l'émetteur.

## 📂 Structure du Projet

```
.
├── server.py           # Serveur WebSocket Python
├── chat.html          # Client HTML/JavaScript
├── requirements.txt   # Dépendances Python (websockets)
├── assets/           # Ressources (GIF de démo)
│   └── demo.gif
└── README.md         # Cette documentation
```

## ✅ Critères de Validation (Cours 3)

- [x] Token invalide → connexion refusée (code 1008)
- [x] Token valide → connexion acceptée
- [x] Messages broadcast à tous les clients connectés
- [x] Timestamp ajouté côté serveur (ISO 8601)
- [x] Notifications `user_joined`/`user_left` fonctionnelles
- [x] Démo multi-clients opérationnelle

## 🔍 Différence Auth WebSocket vs HTTP

**Observation importante** : Contrairement à l'authentification HTTP classique (cookies, headers), l'authentification WebSocket utilise les **query parameters** dans l'URL de connexion :

- **HTTP** : `Authorization: Bearer token123` (header)
- **WebSocket** : `ws://localhost:8080/ws?token=SECRET_TOKEN_123` (query param)

**Pourquoi ?** Le handshake WebSocket est initié par le client JavaScript avec `new WebSocket(url)`, qui ne permet pas de personnaliser les headers facilement. Les query parameters sont donc le moyen standard pour passer le token.

## 📚 Documentation

- [websockets library](https://websockets.readthedocs.io/) - Documentation officielle Python
- [WebSocket Protocol (RFC 6455)](https://datatracker.ietf.org/doc/html/rfc6455) - Spécification du protocole

## 🎓 Auteur

Exercice post-cours 2 - Chat WebSocket avec authentification

---

**🚀 Bon chat !** N'hésitez pas à ouvrir plusieurs onglets pour voir le broadcast en action !
