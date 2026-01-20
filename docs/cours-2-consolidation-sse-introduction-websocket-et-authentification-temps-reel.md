# Cours 2 - Consolidation SSE, Introduction WebSocket et Authentification temps réel

## A. Retour exercice + SSE avancé

### Débriefing : difficultés rencontrées

**Questions de retour :**

* Quelle a été la principale difficulté technique ?
* Les mesures réseau correspondent-elles aux attentes ?
* Différence de requêtes HTTP : polling vs SSE observée ?

**Points techniques fréquents :**

| Difficulté | Cause | Solution |
|------------|-------|----------|
| SSE ne fonctionne pas | Buffering activé | PHP: `ob_implicit_flush()`, Node: pas de buffer, Python: `yield` |
| Pas d'events reçus | Format incorrect | data: <json>\\n\\n (2 retours ligne) |
| CORS bloqué | Headers manquants | `Access-Control-Allow-Origin: *` |
| Connexion se ferme | Timeout serveur | Configurer timeout long ou heartbeat |


---

### SSE avancé : fonctionnalités sous-exploitées

#### 1. Reconnexion automatique avec reprise

**Problème :** Connexion réseau coupée → perte d'events pendant la coupure

**Solution SSE native :**

```mermaid
sequenceDiagram
    participant Client
    participant Serveur
    
    Client->>Serveur: GET /api/stream
    Serveur->>Client: event: message<br/>id: 100<br/>data: {...}
    Serveur->>Client: event: message<br/>id: 101<br/>data: {...}
    
    Note over Client,Serveur: ❌ Connexion coupée
    
    Client->>Serveur: GET /api/stream<br/>Last-Event-ID: 101
    Note right of Serveur: Serveur sait que client<br/>a reçu jusqu'à ID 101
    Serveur->>Client: event: message<br/>id: 102<br/>data: {...}
    Serveur->>Client: event: message<br/>id: 103<br/>data: {...}
```

**Implémentation serveur :**

```
id: 100
data: {"message": "Event 100"}

id: 101
data: {"message": "Event 101"}
```

**Côté client :** `EventSource` envoie automatiquement `Last-Event-ID` header lors de la reconnexion.

**Côté serveur :** Récupérer ce header et renvoyer les events manqués depuis cet ID.


---

#### 2. Events nommés (event types)

**Par défaut :** Tous les events sont de type `message`

**Avec types :**

```
event: userJoined
data: {"username": "Alice"}

event: userLeft
data: {"username": "Bob"}

event: message
data: {"text": "Hello"}
```

**Côté client :**

```javascript
const source = new EventSource('/api/stream');

source.addEventListener('userJoined', (e) => {
    const data = JSON.parse(e.data);
    console.log(`${data.username} joined`);
});

source.addEventListener('userLeft', (e) => {
    const data = JSON.parse(e.data);
    console.log(`${data.username} left`);
});
```

**Usage :** Séparer logiquement différents types d'événements sur un même stream.


---

#### 3. Retry timeout

**Par défaut :** Navigateur reconnecte après 3 secondes de coupure.

**Personnaliser :**

```
retry: 10000

data: {"message": "Event"}
```

**Effet :** Client attendra 10 secondes avant de retenter la connexion.


---

#### 4. Limite 6 connexions simultanées (HTTP/1.1)

**Problème :** Navigateur limite à 6 connexions HTTP/1.1 par domaine.

**Impact :** Utilisateur avec 6 onglets SSE = 7ème bloquée.

**Solutions :**

* **HTTP/2** : Pas de limite de connexions (multiplexing)
* **Sous-domaines différents** : `stream1.example.com`, `stream2.example.com`
* **Design** : Multiplexer plusieurs streams sur une connexion (events nommés)


---

### Authentification SSE

**Besoin :** Connexion SSE persistante = authentifier l'utilisateur.

**3 méthodes possibles :**

#### Méthode 1 : Bearer Token (Header)

```javascript
// ❌ PROBLÈME : EventSource ne permet pas de headers custom
const source = new EventSource('/api/stream', {
    headers: { 'Authorization': 'Bearer abc123' } // N'existe pas !
});
```

**EventSource API ne supporte pas les headers custom.**


---

#### Méthode 2 : Cookie (automatique)

**Serveur :** Envoie un cookie HTTP-only lors du login

```http
Set-Cookie: sessionId=abc123; HttpOnly; Secure; SameSite=Strict
```

**Client :** Cookie envoyé automatiquement avec `EventSource`

```javascript
const source = new EventSource('/api/stream');
// Cookie inclus automatiquement dans la requête HTTP
```

**Serveur :** Valide le cookie à chaque connexion SSE

```python
# Python Flask exemple
@app.route('/api/stream')
def stream():
    session_id = request.cookies.get('sessionId')
    if not is_valid_session(session_id):
        return 'Unauthorized', 401
    
    # ... stream SSE
```

**✅ Méthode recommandée pour SSE** : Simple, sécurisée, standard.


---

#### Méthode 3 : Query Parameter (token dans URL)

```javascript
const token = 'abc123';
const source = new EventSource(`/api/stream?token=${token}`);
```

**Serveur :** Valide le token depuis query params

```php
// PHP exemple
$token = $_GET['token'] ?? '';
if (!validate_token($token)) {
    http_response_code(401);
    exit('Unauthorized');
}
```

**⚠️ Risques :**

* Token visible dans URL → logs serveur, historique navigateur
* Pas de HttpOnly (client peut lire le token)
* Moins sécurisé que cookie

**Usage :** Acceptable pour dev/test, **éviter en prod**.


---

**Tableau comparatif auth SSE :**

| Méthode | Sécurité | Complexité | Support |
|---------|----------|------------|---------|
| **Cookie HttpOnly** | ✅ Élevée | ✅ Simple   | ✅ Natif |
| Query Parameter | ⚠️ Moyenne | ✅ Simple   | ✅ Natif |
| Bearer Header | ❌ Impossible | -          | ❌ Non supporté |


---

## B. WebSocket : différence fondamentale

### Cas où SSE ne suffit pas

**Scénario : Chat temps réel**

**Avec SSE :**

* Envoyer message : `POST /api/messages` (HTTP classique)
* Recevoir messages : `EventSource` sur `/api/stream`

**Pattern hybride HTTP + SSE :**

```mermaid
sequenceDiagram
    participant Alice
    participant Serveur
    participant Bob
    
    Note over Alice,Bob: Connexions SSE établies
    
    Alice->>Serveur: POST /api/messages<br/>{"text": "Hello"}
    Serveur->>Bob: SSE event<br/>data: {"from": "Alice", "text": "Hello"}
    
    Bob->>Serveur: POST /api/messages<br/>{"text": "Hi!"}
    Serveur->>Alice: SSE event<br/>data: {"from": "Bob", "text": "Hi!"}
```

**✅ Fonctionne parfaitement si :**

* Fréquence d'envoi faible (< 10 messages/min par utilisateur)
* Latence < 500ms acceptable
* Infrastructure HTTP standard préservée

**❌ Limite atteinte si :**

* Envoi très fréquent (typing indicators, curseur partagé, gaming)
* Latence critique < 100ms
* Overhead headers HTTP devient significatif


---

### WebSocket : protocole bidirectionnel

**Principe :** Upgrade HTTP → protocole distinct, full-duplex.

```mermaid
sequenceDiagram
    participant Client
    participant Serveur
    
    Client->>Serveur: GET /ws HTTP/1.1<br/>Upgrade: websocket<br/>Connection: Upgrade<br/>Sec-WebSocket-Key: x3JJHMbDL...
    
    Serveur->>Client: HTTP/1.1 101 Switching Protocols<br/>Upgrade: websocket<br/>Connection: Upgrade<br/>Sec-WebSocket-Accept: HSmrc0sM...
    
    Note over Client,Serveur: ✅ Protocole WebSocket établi<br/>Plus de HTTP après ça
    
    Client--)Serveur: Frame: {"type": "message", "text": "Hello"}
    Serveur--)Client: Frame: {"type": "message", "from": "Server"}
    Client--)Serveur: Frame: {"type": "typing"}
    Serveur--)Client: Frame: {"type": "notification"}
```

**Caractéristiques clés :**


1. **Handshake HTTP unique** : Ensuite, protocole binaire distinct (`ws://` ou `wss://`)
2. **Bidirectionnel** : Client et serveur peuvent envoyer à tout moment
3. **Frames légères** : 2-14 octets d'overhead vs 500-800 octets headers HTTP
4. **Connexion persistante** : Tant que non fermée explicitement


---

### Complexités introduites par WebSocket

#### 1. Gestion de l'état de connexion

**SSE :** EventSource gère automatiquement reconnexion.

**WebSocket :** Reconnexion **manuelle**.

```javascript
let ws;
let reconnectInterval = 1000;

function connect() {
    ws = new WebSocket('ws://localhost:8080/ws');
    
    ws.onopen = () => {
        console.log('Connected');
        reconnectInterval = 1000; // Reset délai
    };
    
    ws.onclose = () => {
        console.log('Disconnected, retrying...');
        setTimeout(connect, reconnectInterval);
        reconnectInterval = Math.min(reconnectInterval * 2, 30000); // Exponential backoff
    };
    
    ws.onerror = (error) => {
        console.error('Error:', error);
        ws.close();
    };
}

connect();
```

**Vous devez gérer :**

* Détection de déconnexion
* Stratégie de reconnexion (exponential backoff)
* Rejeu des messages non envoyés pendant coupure
* Resynchronisation état après reconnexion


---

#### 2. Heartbeat (ping/pong)

**Problème :** Connexion TCP peut rester "ouverte" côté client alors que serveur est mort (ou vice-versa).

**Solution :** Ping/Pong périodique pour détecter connexions mortes.

```javascript
// Client
let heartbeatInterval;

ws.onopen = () => {
    heartbeatInterval = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({type: 'ping'}));
        }
    }, 30000); // Ping toutes les 30s
};

ws.onclose = () => {
    clearInterval(heartbeatInterval);
};
```

```python
# Serveur Python (websockets library)
async def handler(websocket):
    try:
        async for message in websocket:
            data = json.loads(message)
            if data['type'] == 'ping':
                await websocket.send(json.dumps({'type': 'pong'}))
            # ... autres messages
    except websockets.ConnectionClosed:
        pass
```

**Ou utiliser ping/pong WebSocket natif** (opcode 0x9/0xA) si la librairie le supporte.


---

#### 3. Infrastructure spécifique

**Reverse proxy (Nginx) :**

```nginx
location /ws {
    proxy_pass http://backend;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_read_timeout 86400; # Connexion longue
}
```

**Load balancing :** Stateful, nécessite sticky sessions ou pub/sub (Redis).

**CDN :** Souvent incompatible (CloudFlare supporte, mais config spéciale).


---

### Authentification WebSocket

**Contrainte majeure :** Après handshake HTTP, **plus de headers HTTP** disponibles.

**Authentification = au moment du handshake uniquement.**

#### Méthode 1 : Cookie (similaire SSE)

```javascript
// Cookie déjà présent (login préalable)
const ws = new WebSocket('ws://localhost:8080/ws');
// Cookie envoyé automatiquement dans le handshake HTTP
```

**Serveur :** Valide le cookie pendant le handshake.

```python
# Python websockets
async def handler(websocket, path):
    cookies = websocket.request_headers.get('Cookie', '')
    session_id = parse_cookie(cookies, 'sessionId')
    
    if not is_valid_session(session_id):
        await websocket.close(1008, 'Unauthorized')
        return
    
    # Connexion autorisée
```

**✅ Sécurisé, standard.**


---

#### Méthode 2 : Token dans URL (query parameter)

```javascript
const token = 'abc123';
const ws = new WebSocket(`ws://localhost:8080/ws?token=${token}`);
```

**Serveur :** Extraire token depuis URL du handshake.

```javascript
// Node.js (ws library)
const WebSocket = require('ws');
const url = require('url');

wss.on('connection', (ws, req) => {
    const params = url.parse(req.url, true).query;
    const token = params.token;
    
    if (!validateToken(token)) {
        ws.close(1008, 'Unauthorized');
        return;
    }
    
    // Connexion autorisée
});
```

**⚠️ Mêmes risques que SSE** : token visible dans logs, URL.

**Usage pratique :** Courant pour simplicité, mais moins sécurisé que cookie.


---

#### Méthode 3 : Authentification par message (après connexion)

**Alternative :** Connexion WebSocket sans auth, puis envoyer token dans premier message.

```javascript
const ws = new WebSocket('ws://localhost:8080/ws');

ws.onopen = () => {
    // Envoyer token en premier message
    ws.send(JSON.stringify({
        type: 'auth',
        token: 'abc123'
    }));
};
```

**Serveur :** Bloquer tous les messages sauf `auth` jusqu'à authentification réussie.

```python
async def handler(websocket):
    authenticated = False
    
    async for message in websocket:
        data = json.loads(message)
        
        if not authenticated:
            if data['type'] == 'auth' and validate_token(data['token']):
                authenticated = True
                await websocket.send(json.dumps({'type': 'auth_success'}))
            else:
                await websocket.close(1008, 'Unauthorized')
            continue
        
        # Messages normaux après auth
```

**✅ Flexible** : permet refresh token, re-auth sans reconnexion.

**⚠️ Complexe** : état "pending auth" à gérer.


---

**Tableau comparatif auth WebSocket :**

| Méthode | Sécurité | Complexité | Refresh token |
|---------|----------|------------|---------------|
| **Cookie HttpOnly** | ✅ Élevée | ✅ Simple   | ⚠️ Reconnexion |
| Query Parameter | ⚠️ Moyenne | ✅ Simple   | ⚠️ Reconnexion |
| Auth par message | ✅ Élevée | ⚠️ Complexe | ✅ Sans reconnexion |


---

### Comparaison SSE vs WebSocket

| Critère | SSE | WebSocket |
|---------|-----|-----------|
| **Direction** | Serveur → Client | ↔ Bidirectionnel |
| **Protocole** | HTTP standard | Protocole distinct après handshake |
| **Reconnexion** | ✅ Automatique | ⚠️ Manuelle |
| **Auth** | Cookie natif | Cookie ou token URL |
| **Infrastructure** | ✅ HTTP standard | ⚠️ Config spéciale |
| **Overhead/message** | Headers HTTP (\~600o) | Frame (2-14o) |
| **Latence** | Quasi-instantané | < 100ms   |
| **Complexité code** | ✅ Simple | ⚠️ Gestion état |
| **Support navigateurs** | ✅ (sauf IE) | ✅ Universel |


---

## C. Pattern hybride HTTP + SSE (30min)

### Le pattern le plus courant en production

**Réalité :** La majorité des applications "temps réel" utilisent **HTTP + SSE**, pas WebSocket.

**Pourquoi ?**


1. **Fréquence d'envoi client faible** : < 10 actions/min par utilisateur (messages, likes, actions)
2. **Infrastructure HTTP standard** : Reverse proxy, CDN, monitoring existants
3. **Simplicité** : Authentification REST classique, pas de gestion état WebSocket
4. **Robustesse** : Reconnexion SSE automatique, moins de edge cases


---

### Exemple : Application de chat

#### Implémentation HTTP + SSE

**Envoyer un message :**

```javascript
async function sendMessage(text) {
    await fetch('/api/messages', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            // Cookie sessionId envoyé automatiquement
        },
        body: JSON.stringify({ text })
    });
}
```

**Recevoir des messages :**

```javascript
const source = new EventSource('/api/stream');
// Cookie sessionId envoyé automatiquement

source.addEventListener('message', (e) => {
    const message = JSON.parse(e.data);
    displayMessage(message);
});
```

**Architecture serveur :**

```mermaid
graph LR
    A[Client Alice] -->|POST /api/messages| B[API REST]
    B -->|Stocke message| C[Base de données]
    B -->|Notifie| D[Event Bus]
    D -->|Push SSE| E[Client Bob]
    D -->|Push SSE| F[Client Charlie]
    
    E -->|POST /api/messages| B
    F -->|POST /api/messages| B
```

**Avantages :**

* Authentification standard (cookie session)
* Scaling horizontal simple (load balancer HTTP classique)
* Logs et monitoring standards
* Rate limiting sur API REST classique


---

#### Comparaison avec WebSocket full

**Même chat en WebSocket :**

```javascript
ws.onopen = () => {
    ws.send(JSON.stringify({
        type: 'auth',
        token: 'abc123'
    }));
};

function sendMessage(text) {
    ws.send(JSON.stringify({
        type: 'message',
        text: text
    }));
}

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    if (data.type === 'message') {
        displayMessage(data);
    }
};
```

**Différences observées :**

| Aspect | HTTP + SSE | WebSocket |
|--------|------------|-----------|
| **Latence envoi** | \~100-300ms (POST HTTP) | \~10-50ms (frame WS) |
| **Latence réception** | Instantané (push SSE) | Instantané (push WS) |
| **Complexité auth** | Cookie standard | Token URL ou message |
| **Reconnexion** | Automatique (SSE) | Manuelle (WS) |
| **Scaling** | Stateless (POST) + pub/sub (SSE) | Stateful (sticky sessions) |

**Conclusion mesurée :**

Pour un chat avec **envoi < 1 msg/sec par user**, l'écart de latence (\~200ms) est **imperceptible** pour l'utilisateur.

**WebSocket justifié seulement si :**

* Envois très fréquents (typing indicators temps réel, curseur partagé)
* Latence < 50ms critique (gaming, trading)


---

### Quand choisir quoi ? (arbre affiné)

```mermaid
graph TD
    A[Besoin temps réel ?] -->|NON| B[HTTP classique]
    A -->|OUI| C[Client envoie fréquemment<br/>> 10 msg/min ?]
    
    C -->|NON| D{Latence critique<br/>< 100ms ?}
    D -->|NON| E[HTTP + SSE<br/>Pattern hybride ✅]
    D -->|OUI| F[WebSocket]
    
    C -->|OUI| G{Latence critique<br/>< 50ms ?}
    G -->|NON| H[HTTP + SSE<br/>Acceptable]
    G -->|OUI| I[WebSocket ✅]
    
    style E fill:#90EE90
    style F fill:#FFB6C1
    style H fill:#DDA0DD
    style I fill:#FFB6C1
```

**Règle pratique :**

* **Notifications, feeds, dashboards** → SSE
* **Chat, messaging, forums** → HTTP + SSE
* **Collaboration temps réel (docs partagés), gaming, trading** → WebSocket


---

## Synthèse cours 2

### Ce que vous devez retenir

**SSE avancé :**

* ✅ Reconnexion automatique avec `Last-Event-ID`
* ✅ Events nommés pour typer les messages
* ✅ Authentification par cookie (HttpOnly) = méthode recommandée
* ⚠️ Limite 6 connexions HTTP/1.1 (résolue en HTTP/2)

**WebSocket :**

* ✅ Bidirectionnel, latence minimale, full-duplex
* ⚠️ Protocole distinct après handshake (pas HTTP)
* ⚠️ Reconnexion manuelle, heartbeat nécessaire, infrastructure spécifique
* ⚠️ Authentification au handshake uniquement (sauf pattern auth par message)

**Pattern hybride HTTP + SSE :**

* ✅ Suffit pour 80% des cas "temps réel"
* ✅ Infrastructure standard, simplicité, robustesse
* ✅ Latence acceptable (< 300ms) pour chat, messaging

**Décision :**

* WebSocket justifié **seulement** si : envoi fréquent (> 10/min) ET latence < 50ms critique
* Sinon : HTTP + SSE est plus simple, robuste, maintenable


---