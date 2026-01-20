# Exo entre cours 2 et 3

## Exercice post-cours 2 : Chat WebSocket avec authentification

**Objectif :** Implémenter un chat public avec WebSocket et authentification par token au handshake.

### Spécifications

**Fonctionnel :**

* Chat public : tous les connectés voient tous les messages
* Envoi message avec pseudo
* Affichage temps réel des messages de tous les utilisateurs
* Pas d'historique (messages temps réel uniquement)

**Technique :**

* WebSocket sur `ws://localhost:8080/ws`
* **Authentification :** token passé en query parameter au handshake
* **Validation serveur :** token hardcodé `SECRET_TOKEN_123` (pas de JWT, focus = passage du token)
* Si token invalide → fermer connexion avec code 1008 (policy violation)

**CORS :** Activé (client fourni tourne en `file://`)

**Format messages WebSocket :**

**Client → Serveur (envoi message) :**

```json
{
    "type": "message",
    "username": "Alice",
    "text": "Hello everyone!"
}
```

**Serveur → Clients (broadcast message) :**

```json
{
    "type": "message",
    "username": "Alice",
    "text": "Hello everyone!",
    "timestamp": "2025-10-20T14:30:00Z"
}
```

**Serveur → Client (notification connexion) :**

```json
{
    "type": "user_joined",
    "username": "Alice",
    "timestamp": "2025-10-20T14:30:00Z"
}
```

**Serveur → Client (notification déconnexion) :**

```json
{
    "type": "user_left",
    "username": "Alice",
    "timestamp": "2025-10-20T14:30:00Z"
}
```


---

### Client fourni (HTML/JS)

```html
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Chat WebSocket</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        .container {
            background: white;
            border-radius: 12px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
            width: 100%;
            max-width: 600px;
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            text-align: center;
        }
        .header h1 {
            font-size: 24px;
            margin-bottom: 8px;
        }
        .status {
            font-size: 14px;
            opacity: 0.9;
        }
        .status.connected { color: #10b981; }
        .status.disconnected { color: #ef4444; }
        .status.connecting { color: #f59e0b; }
        
        .login-form {
            padding: 30px;
        }
        .login-form input {
            width: 100%;
            padding: 12px;
            border: 2px solid #e5e7eb;
            border-radius: 6px;
            font-size: 16px;
            margin-bottom: 12px;
        }
        .login-form input:focus {
            outline: none;
            border-color: #667eea;
        }
        .login-form button {
            width: 100%;
            padding: 12px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 6px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            transition: transform 0.2s;
        }
        .login-form button:hover {
            transform: translateY(-2px);
        }
        .login-form button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
            transform: none;
        }
        
        .chat-container {
            display: none;
            flex-direction: column;
            height: 600px;
        }
        .chat-container.active {
            display: flex;
        }
        
        .messages {
            flex: 1;
            overflow-y: auto;
            padding: 20px;
            background: #f9fafb;
        }
        .message {
            margin-bottom: 16px;
            animation: slideIn 0.3s ease;
        }
        @keyframes slideIn {
            from {
                opacity: 0;
                transform: translateY(10px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }
        .message.system {
            text-align: center;
            color: #6b7280;
            font-size: 14px;
            font-style: italic;
        }
        .message.user .username {
            font-weight: 600;
            color: #667eea;
            margin-bottom: 4px;
        }
        .message.user .text {
            background: white;
            padding: 12px;
            border-radius: 8px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }
        .message.user .timestamp {
            font-size: 12px;
            color: #9ca3af;
            margin-top: 4px;
        }
        
        .input-area {
            padding: 20px;
            background: white;
            border-top: 2px solid #e5e7eb;
            display: flex;
            gap: 12px;
        }
        .input-area input {
            flex: 1;
            padding: 12px;
            border: 2px solid #e5e7eb;
            border-radius: 6px;
            font-size: 16px;
        }
        .input-area input:focus {
            outline: none;
            border-color: #667eea;
        }
        .input-area button {
            padding: 12px 24px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 6px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            transition: transform 0.2s;
        }
        .input-area button:hover {
            transform: translateY(-2px);
        }
        .input-area button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
            transform: none;
        }
        
        .error {
            background: #fee2e2;
            color: #991b1b;
            padding: 12px;
            border-radius: 6px;
            margin-bottom: 12px;
            text-align: center;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>💬 Chat WebSocket</h1>
            <div class="status" id="status">Déconnecté</div>
        </div>
        
        <div class="login-form" id="loginForm">
            <div class="error" id="error" style="display: none;"></div>
            <input type="text" id="usernameInput" placeholder="Votre pseudo" maxlength="20" autofocus>
            <input type="text" id="tokenInput" placeholder="Token (SECRET_TOKEN_123)" value="SECRET_TOKEN_123">
            <button id="connectBtn">Se connecter</button>
        </div>
        
        <div class="chat-container" id="chatContainer">
            <div class="messages" id="messages"></div>
            <div class="input-area">
                <input type="text" id="messageInput" placeholder="Votre message..." maxlength="500">
                <button id="sendBtn">Envoyer</button>
            </div>
        </div>
    </div>

    <script>
        const WS_URL = 'ws://localhost:8080/ws';
        
        let ws = null;
        let username = '';
        let reconnectAttempts = 0;
        const MAX_RECONNECT_ATTEMPTS = 5;
        
        // Éléments DOM
        const loginForm = document.getElementById('loginForm');
        const chatContainer = document.getElementById('chatContainer');
        const usernameInput = document.getElementById('usernameInput');
        const tokenInput = document.getElementById('tokenInput');
        const connectBtn = document.getElementById('connectBtn');
        const messagesDiv = document.getElementById('messages');
        const messageInput = document.getElementById('messageInput');
        const sendBtn = document.getElementById('sendBtn');
        const statusDiv = document.getElementById('status');
        const errorDiv = document.getElementById('error');
        
        // Connexion WebSocket
        function connect() {
            username = usernameInput.value.trim();
            const token = tokenInput.value.trim();
            
            if (!username) {
                showError('Veuillez entrer un pseudo');
                return;
            }
            
            if (!token) {
                showError('Veuillez entrer un token');
                return;
            }
            
            hideError();
            updateStatus('connecting', 'Connexion en cours...');
            connectBtn.disabled = true;
            
            // Connexion avec token en query parameter
            ws = new WebSocket(`${WS_URL}?token=${encodeURIComponent(token)}`);
            
            ws.onopen = () => {
                console.log('✅ WebSocket connected');
                updateStatus('connected', `Connecté en tant que ${username}`);
                reconnectAttempts = 0;
                
                // Afficher le chat
                loginForm.style.display = 'none';
                chatContainer.classList.add('active');
                messageInput.focus();
            };
            
            ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    handleMessage(data);
                } catch (error) {
                    console.error('Error parsing message:', error);
                }
            };
            
            ws.onerror = (error) => {
                console.error('❌ WebSocket error:', error);
            };
            
            ws.onclose = (event) => {
                console.log('WebSocket closed:', event.code, event.reason);
                updateStatus('disconnected', 'Déconnecté');
                
                // Si erreur auth (code 1008), afficher erreur
                if (event.code === 1008) {
                    showError('Authentification échouée : token invalide');
                    chatContainer.classList.remove('active');
                    loginForm.style.display = 'block';
                    connectBtn.disabled = false;
                    return;
                }
                
                // Tentative de reconnexion
                if (reconnectAttempts < MAX_RECONNECT_ATTEMPTS) {
                    reconnectAttempts++;
                    const delay = Math.min(1000 * Math.pow(2, reconnectAttempts), 10000);
                    updateStatus('connecting', `Reconnexion dans ${delay/1000}s...`);
                    setTimeout(connect, delay);
                } else {
                    showError('Impossible de se reconnecter. Rechargez la page.');
                    chatContainer.classList.remove('active');
                    loginForm.style.display = 'block';
                    connectBtn.disabled = false;
                }
            };
        }
        
        // Envoi message
        function sendMessage() {
            const text = messageInput.value.trim();
            
            if (!text) return;
            if (!ws || ws.readyState !== WebSocket.OPEN) {
                showError('Non connecté au serveur');
                return;
            }
            
            ws.send(JSON.stringify({
                type: 'message',
                username: username,
                text: text
            }));
            
            messageInput.value = '';
            messageInput.focus();
        }
        
        // Gestion des messages reçus
        function handleMessage(data) {
            switch (data.type) {
                case 'message':
                    addUserMessage(data.username, data.text, data.timestamp);
                    break;
                case 'user_joined':
                    addSystemMessage(`${data.username} a rejoint le chat`);
                    break;
                case 'user_left':
                    addSystemMessage(`${data.username} a quitté le chat`);
                    break;
                default:
                    console.log('Unknown message type:', data.type);
            }
        }
        
        // Affichage messages
        function addUserMessage(username, text, timestamp) {
            const messageDiv = document.createElement('div');
            messageDiv.className = 'message user';
            
            const time = new Date(timestamp).toLocaleTimeString('fr-FR', {
                hour: '2-digit',
                minute: '2-digit'
            });
            
            messageDiv.innerHTML = `
                <div class="username">${escapeHtml(username)}</div>
                <div class="text">${escapeHtml(text)}</div>
                <div class="timestamp">${time}</div>
            `;
            
            messagesDiv.appendChild(messageDiv);
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
        }
        
        function addSystemMessage(text) {
            const messageDiv = document.createElement('div');
            messageDiv.className = 'message system';
            messageDiv.textContent = text;
            
            messagesDiv.appendChild(messageDiv);
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
        }
        
        // Utilitaires
        function updateStatus(state, text) {
            statusDiv.className = `status ${state}`;
            statusDiv.textContent = text;
        }
        
        function showError(message) {
            errorDiv.textContent = message;
            errorDiv.style.display = 'block';
        }
        
        function hideError() {
            errorDiv.style.display = 'none';
        }
        
        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }
        
        // Event listeners
        connectBtn.addEventListener('click', connect);
        
        usernameInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') connect();
        });
        
        tokenInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') connect();
        });
        
        sendBtn.addEventListener('click', sendMessage);
        
        messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') sendMessage();
        });
        
        // Gestion déconnexion
        window.addEventListener('beforeunload', () => {
            if (ws && ws.readyState === WebSocket.OPEN) {
                ws.close();
            }
        });
    </script>
</body>
</html>
```


---

### Snippets serveur

#### PHP

```php
<?php
// server.php
// Installer : composer require cboden/ratchet
// Lancer : php server.php

require __DIR__ . '/vendor/autoload.php';

use Ratchet\Server\IoServer;
use Ratchet\Http\HttpServer;
use Ratchet\WebSocket\WsServer;
use Ratchet\MessageComponentInterface;
use Ratchet\ConnectionInterface;

class ChatServer implements MessageComponentInterface {
    protected $clients;
    private const SECRET_TOKEN = 'SECRET_TOKEN_123';
    
    public function __construct() {
        $this->clients = new \SplObjectStorage;
    }
    
    public function onOpen(ConnectionInterface $conn) {
        // TODO : Extraire et valider le token depuis query parameters
        // $queryParams = [];
        // parse_str($conn->httpRequest->getUri()->getQuery(), $queryParams);
        // $token = $queryParams['token'] ?? '';
        
        // if ($token !== self::SECRET_TOKEN) {
        //     $conn->close(1008); // Policy violation
        //     return;
        // }
        
        $this->clients->attach($conn);
        echo "Nouvelle connexion : {$conn->resourceId}\n";
        
        // TODO : Broadcast notification user_joined
    }
    
    public function onMessage(ConnectionInterface $from, $msg) {
        echo "Message reçu de {$from->resourceId}: $msg\n";
        
        $data = json_decode($msg, true);
        
        if ($data['type'] === 'message') {
            // TODO : Broadcast le message à tous les clients
            // Ajouter timestamp
            // Format : {"type": "message", "username": "...", "text": "...", "timestamp": "..."}
        }
    }
    
    public function onClose(ConnectionInterface $conn) {
        $this->clients->detach($conn);
        echo "Connexion fermée : {$conn->resourceId}\n";
        
        // TODO : Broadcast notification user_left
    }
    
    public function onError(ConnectionInterface $conn, \Exception $e) {
        echo "Erreur : {$e->getMessage()}\n";
        $conn->close();
    }
}

$server = IoServer::factory(
    new HttpServer(
        new WsServer(
            new ChatServer()
        )
    ),
    8080
);

echo "🚀 Serveur WebSocket démarré sur ws://localhost:8080\n";
$server->run();
```

**📚 Documentation Ratchet :** http://socketo.me/


---

#### Python (websockets)

```python
# server.py
# Installer : pip install websockets
# Lancer : python server.py

import asyncio
import websockets
import json
from datetime import datetime
from urllib.parse import urlparse, parse_qs

SECRET_TOKEN = 'SECRET_TOKEN_123'
connected_clients = set()

async def handler(websocket, path):
    """Gestion d'une connexion WebSocket"""
    
    # TODO : Extraire et valider le token depuis query parameters
    # parsed = urlparse(path)
    # params = parse_qs(parsed.query)
    # token = params.get('token', [''])[0]
    
    # if token != SECRET_TOKEN:
    #     await websocket.close(1008, 'Unauthorized')
    #     return
    
    # Connexion validée
    connected_clients.add(websocket)
    print(f"✅ Nouvelle connexion (total: {len(connected_clients)})")
    
    # TODO : Broadcast notification user_joined (nécessite stocker username)
    
    try:
        async for message in websocket:
            print(f"📩 Message reçu: {message}")
            data = json.loads(message)
            
            if data['type'] == 'message':
                # TODO : Broadcast à tous les clients
                # Ajouter timestamp
                # Format : {"type": "message", "username": "...", "text": "...", "timestamp": "..."}
                
                broadcast_data = {
                    'type': 'message',
                    'username': data['username'],
                    'text': data['text'],
                    'timestamp': datetime.utcnow().isoformat() + 'Z'
                }
                
                # Broadcast à tous les clients connectés
                websockets.broadcast(connected_clients, json.dumps(broadcast_data))
                
    except websockets.ConnectionClosed:
        print("❌ Connexion fermée")
    finally:
        connected_clients.remove(websocket)
        print(f"📉 Client déconnecté (total: {len(connected_clients)})")
        
        # TODO : Broadcast notification user_left

async def main():
    print("🚀 Serveur WebSocket démarré sur ws://localhost:8080")
    async with websockets.serve(handler, "0.0.0.0", 8080):
        await asyncio.Future()  # Run forever

if __name__ == "__main__":
    asyncio.run(main())
```

**📚 Documentation websockets :** https://websockets.readthedocs.io/


---

#### TypeScript (Node.js + ws)

```typescript
// server.ts
// Installer : npm install ws @types/ws
// Lancer : npx ts-node server.ts

import WebSocket, { WebSocketServer } from 'ws';
import { IncomingMessage } from 'http';
import url from 'url';

const SECRET_TOKEN = 'SECRET_TOKEN_123';
const wss = new WebSocketServer({ port: 8080 });

interface Client {
    ws: WebSocket;
    username?: string;
}

const clients = new Set<Client>();

wss.on('connection', (ws: WebSocket, req: IncomingMessage) => {
    // TODO : Extraire et valider le token depuis query parameters
    // const params = url.parse(req.url || '', true).query;
    // const token = params.token as string;
    
    // if (token !== SECRET_TOKEN) {
    //     ws.close(1008, 'Unauthorized');
    //     return;
    // }
    
    const client: Client = { ws };
    clients.add(client);
    console.log(`✅ Nouvelle connexion (total: ${clients.size})`);
    
    ws.on('message', (data: Buffer) => {
        const message = JSON.parse(data.toString());
        console.log('📩 Message reçu:', message);
        
        if (message.type === 'message') {
            // Stocker username
            client.username = message.username;
            
            // TODO : Broadcast à tous les clients
            // Ajouter timestamp
            const broadcastData = {
                type: 'message',
                username: message.username,
                text: message.text,
                timestamp: new Date().toISOString()
            };
            
            broadcast(broadcastData);
        }
    });
    
    ws.on('close', () => {
        clients.delete(client);
        console.log(`❌ Client déconnecté (total: ${clients.size})`);
        
        // TODO : Broadcast notification user_left
    });
    
    ws.on('error', (error) => {
        console.error('Erreur WebSocket:', error);
    });
});

function broadcast(data: any) {
    const message = JSON.stringify(data);
    clients.forEach(client => {
        if (client.ws.readyState === WebSocket.OPEN) {
            client.ws.send(message);
        }
    });
}

console.log('🚀 Serveur WebSocket démarré sur ws://localhost:8080');
```

**📚 Documentation ws :** https://github.com/websockets/ws


---

#### Java (Spring Boot WebSocket)

```java
// WebSocketConfig.java
package com.example.chat;

import org.springframework.context.annotation.Configuration;
import org.springframework.web.socket.config.annotation.*;

@Configuration
@EnableWebSocket
public class WebSocketConfig implements WebSocketConfigurer {
    
    @Override
    public void registerWebSocketHandlers(WebSocketHandlerRegistry registry) {
        registry.addHandler(new ChatHandler(), "/ws")
                .setAllowedOrigins("*");
    }
}

// ChatHandler.java
package com.example.chat;

import org.springframework.web.socket.*;
import org.springframework.web.socket.handler.TextWebSocketHandler;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.time.Instant;
import java.util.*;
import java.util.concurrent.CopyOnWriteArraySet;

public class ChatHandler extends TextWebSocketHandler {
    
    private static final String SECRET_TOKEN = "SECRET_TOKEN_123";
    private static final Set<WebSocketSession> sessions = new CopyOnWriteArraySet<>();
    private static final ObjectMapper mapper = new ObjectMapper();
    
    @Override
    public void afterConnectionEstablished(WebSocketSession session) throws Exception {
        // TODO : Extraire et valider le token depuis query parameters
        // String query = session.getUri().getQuery();
        // Map<String, String> params = parseQuery(query);
        // String token = params.get("token");
        
        // if (!SECRET_TOKEN.equals(token)) {
        //     session.close(CloseStatus.POLICY_VIOLATION);
        //     return;
        // }
        
        sessions.add(session);
        System.out.println("✅ Nouvelle connexion (total: " + sessions.size() + ")");
        
        // TODO : Broadcast notification user_joined
    }
    
    @Override
    protected void handleTextMessage(WebSocketSession session, TextMessage message) throws Exception {
        System.out.println("📩 Message reçu: " + message.getPayload());
        
        Map<String, Object> data = mapper.readValue(message.getPayload(), Map.class);
        
        if ("message".equals(data.get("type"))) {
            // TODO : Broadcast à tous les clients
            // Ajouter timestamp
            Map<String, Object> broadcastData = new HashMap<>();
            broadcastData.put("type", "message");
            broadcastData.put("username", data.get("username"));
            broadcastData.put("text", data.get("text"));
            broadcastData.put("timestamp", Instant.now().toString());
            
            String broadcastMessage = mapper.writeValueAsString(broadcastData);
            broadcast(broadcastMessage);
        }
    }
    
    @Override
    public void afterConnectionClosed(WebSocketSession session, CloseStatus status) throws Exception {
        sessions.remove(session);
        System.out.println("❌ Client déconnecté (total: " + sessions.size() + ")");
        
        // TODO : Broadcast notification user_left
    }
    
    private void broadcast(String message) throws Exception {
        for (WebSocketSession session : sessions) {
            if (session.isOpen()) {
                session.sendMessage(new TextMessage(message));
            }
        }
    }
    
    private Map<String, String> parseQuery(String query) {
        // TODO : Parser query string
        Map<String, String> params = new HashMap<>();
        if (query != null) {
            for (String param : query.split("&")) {
                String[] pair = param.split("=");
                if (pair.length == 2) {
                    params.put(pair[0], pair[1]);
                }
            }
        }
        return params;
    }
}
```

**📚 Documentation Spring WebSocket :** https://spring.io/guides/gs/messaging-stomp-websocket/


---

### Consignes détaillées

**Temps estimé :** 3-4h

**Étapes recommandées :**


1. **Démarrer avec le client fourni** (copier `chat.html`)
2. **Implémenter validation token** : extraire depuis query params, comparer avec `SECRET_TOKEN_123`
3. **Gérer connexion/déconnexion** : ajouter client à la liste, retirer à la déconnexion
4. **Broadcast messages** : recevoir message d'un client, l'envoyer à tous les autres
5. **Ajouter timestamp** côté serveur (ISO 8601)
6. **Bonus** : Implémenter notifications `user_joined` / `user_left` (stocker username par client)

**Livrables :**

✅ **Code serveur fonctionnel** (stack au choix) ✅ **Démo** : ouvrir 2-3 onglets navigateur, envoyer messages, vérifier broadcast ✅ **Observation** : différence auth WebSocket (token URL) vs auth HTTP classique (cookie)

**Critères de validation (cours 3) :**

* ✅ Token invalide → connexion refusée (code 1008)
* ✅ Token valide → connexion acceptée
* ✅ Messages broadcast à tous les clients connectés
* ✅ Timestamp ajouté côté serveur
* ✅ Démo fonctionnelle multi-clients