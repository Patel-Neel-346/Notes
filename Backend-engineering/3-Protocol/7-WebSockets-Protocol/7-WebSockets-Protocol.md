---
title: WebSockets — HTTP Upgrade Handshake, Full-Duplex Messaging & Chat Server Lab
tags:
  - backend-engineering
  - networking
  - websockets
  - http
  - tcp
  - real-time
  - full-duplex
  - push-model
type: technical-note
status: active
source: Hussein Nasser — Backend Engineering Course · WebSockets
related:
  - "[[Backend-engineering/3-Protocol/5-TCP-Protocol/5-TCP-Protocol|5. TCP Protocol]]"
  - "[[Backend-engineering/3-Protocol/6-TLS-Protocol/6-TLS-Protocol|6. TLS Protocol]]"
  - "[[Backend-engineering/3-Protocol/8-HTTP-Protocol/8-HTTP-Protocol|8. HTTP/1.1 Protocol]]"
  - "[[Backend-engineering/2-Communication-patterns/7-Communication-patterns/4.Server-Sent-Events|Server-Sent Events (SSE)]]"
  - "[[Backend-engineering/2-Communication-patterns/7-Communication-patterns/3.Long-Polling|Long Polling]]"
  - "[[Backend-engineering/2-Communication-patterns/7-Communication-patterns/7.Stateless-vs-Stateful|Stateless vs. Stateful]]"
---

# 🔌 WebSockets — Full-Duplex Bidirectional Communication on the Web

**WebSockets** (`ws://` and `wss://`) provide **true bidirectional, full-duplex communication** inside web browsers without exposing dangerous raw TCP sockets directly to client-side JavaScript. Instead, a WebSocket classically begins as a valid **HTTP/1.1** request, negotiates a protocol switch (`101 Switching Protocols`), and then **reuses the underlying persistent TCP connection** for low-overhead, two-way messaging.

### Quick Mental Model

- **Why not expose raw TCP to browsers?** Raw TCP lets any script on any visited webpage connect to arbitrary internal servers, SSH, SMTP, or databases. Wrapping startup inside an **HTTP `Upgrade` handshake** keeps browser security intact while unlocking full-duplex TCP afterward.
- **How the upgrade works:** Client sends an HTTP/1.1 `GET` with `Upgrade: websocket`; Server replies `101 Switching Protocols`. From that moment on, HTTP stops on that socket and both sides push WebSocket frames freely in either direction.
- **Stateful & persistent:** Unlike standard stateless HTTP requests, each client holds a pinned long-lived TCP connection (`ping`/`pong` heartbeats keep idle links alive across routers and proxies).

### Topics Covered

- **§1.** Why WebSockets Exist — HTTP/1.0 vs. HTTP/1.1 & `ws://` / `wss://` (`00:00–04:05`)
- **§2.** The WebSocket Handshake in Detail (`101 Switching Protocols`) (`04:05–05:40`)
- **§3.** Real-World Use Cases (`05:40–06:25`)
- **§4.** Pros, Cons, Scaling & When to Use SSE / Long Polling Instead (`06:25–10:20`)
- **§5.** Hands-On Lab — Multi-User Chat App (Node.js + Browser DevTools + Bug Fix) (`10:20–21:20`)
- **§6.** Interview Q&A & Glossary

---

## 1. Why WebSockets Exist — From HTTP/1.0 to Persistent Upgrade

![WebSockets Overview & HTTP Upgrade](images/websockets-overview-and-upgrade.png)
*Figure 1: WebSockets rides on HTTP/1.1 persistent connections — opening with `GET ... UPGRADE` and `101 Switching Protocols`, then allowing unconstrained bidirectional messages.*

### Why Persistent HTTP/1.1 Was Needed First
- **HTTP/1.0:** Open TCP → send 1 request → receive 1 response → close TCP. By default, persistent two-way communication was impossible because every exchange tore down the socket.
- **HTTP/1.1 (`keep-alive`):** Introduced **persistent TCP connections** kept open across multiple requests. Because the TCP socket already stays open, WebSockets could reuse that connection and upgrade it into a full-duplex channel.

### How It Works at High Level
1. Client connects over **TCP** (port `80` for `ws://`, or port `443` over TLS for `wss://`).
2. Client sends an HTTP/1.1 `GET` request asking to upgrade the connection.
3. Server validates the request and replies **`HTTP/1.1 101 Switching Protocols`**.
4. **Protocol switch complete:** Neither side speaks HTTP on that socket anymore. Both client and server can push messages at any time, even simultaneously, until either closes the connection.

---

## 2. The WebSocket Handshake in Detail

![WebSocket Handshake Headers](images/websocket-handshake-headers.jpg)
*Figure 2: Exact HTTP/1.1 request and `101 Switching Protocols` response headers exchanged during a WebSocket handshake.*

### Client Upgrade Request
```http
GET /chat HTTP/1.1
Host: server.example.com
Upgrade: websocket
Connection: Upgrade
Sec-WebSocket-Key: x3JJHMbDL1EzLkh9GBhXDw==
Sec-WebSocket-Protocol: chat, superchat
Sec-WebSocket-Version: 13
Origin: http://example.com
```

- **`Upgrade: websocket` & `Connection: Upgrade`:** **Hop-by-hop headers** asking the server to switch this TCP connection from HTTP to the WebSocket protocol. Because they apply to one hop only, every proxy along the way must understand them and pass the upgrade on itself.
- **`Sec-WebSocket-Key`:** Random Base64-encoded nonce sent by the client to prove the request is a genuine WebSocket handshake.
- **`Sec-WebSocket-Protocol`:** Optional subprotocols understood by the application (here, `chat` or `superchat`). This is app-level metadata rather than part of the core framing spec.
- **`Sec-WebSocket-Version: 13`:** Standard WebSocket protocol version (RFC 6455).
- **`Origin`:** Browser-supplied origin header so the server can reject unauthorized cross-site WebSocket connections. The browser does **not** block cross-origin WebSockets by itself (no CORS), so the server **must** check `Origin`, or a malicious site can open a socket using the user's cookies (**Cross-Site WebSocket Hijacking**).

### Server `101` Response
```http
HTTP/1.1 101 Switching Protocols
Upgrade: websocket
Connection: Upgrade
Sec-WebSocket-Accept: HSmrc0sMlYUkAGmm5OPpG2HaGWk=
Sec-WebSocket-Protocol: chat
```

- **`101 Switching Protocols`:** Confirms the socket is now speaking WebSocket instead of HTTP.
- **`Sec-WebSocket-Accept`:** Derived by taking `Sec-WebSocket-Key`, concatenating the standard RFC 6455 magic GUID (`258EAFA5-E914-47DA-95CA-C5AB0DC85B11`), hashing with **SHA-1**, and Base64-encoding the digest. This ensures a normal HTTP server or non-WebSocket endpoint cannot accidentally trigger a handshake.
- **`Sec-WebSocket-Protocol: chat`:** Server selects **one** of the requested subprotocols that it actually supports (here `chat`, not `superchat`).

### After the Upgrade — WebSocket Frames
Data now travels as small binary **frames** (header of 2–14 bytes), and one message can be split over several frames.

| Opcode | Frame | Purpose |
| :---: | :--- | :--- |
| `0x0` | Continuation | Next part of a fragmented message |
| `0x1` | Text | UTF-8 message |
| `0x2` | Binary | Raw bytes |
| `0x8` | Close | Closing handshake |
| `0x9` | Ping | Heartbeat request |
| `0xA` | Pong | Heartbeat reply |

- Frames sent from **client → server** must be **masked** (XORed with a random 4-byte key) to protect proxies from cache-poisoning attacks. Server → client frames are not masked. Masking is **not** encryption; use `wss://` for that.
- **HTTP/2 and HTTP/3** can also carry WebSockets, using an **Extended `CONNECT`** request instead of `Upgrade` ([RFC 8441](https://www.rfc-editor.org/rfc/rfc8441), [RFC 9220](https://www.rfc-editor.org/rfc/rfc9220)).

---

## 3. Real-World Use Cases

WebSockets shine whenever **both** client and server must emit low-latency events continuously:

- **Real-Time Chat & Messaging:** WhatsApp Web, Slack, and Discord text channels *(note: Discord uses WebSockets for real-time events/chat and **WebRTC** over UDP for voice/video media)*.
- **Live Feeds & Streaming Events:** Live sports tickers, collaborative cursors, and Twitch live chat/stream metadata.
- **Multiplayer Browser Games:** Frequent bidirectional player actions and server state broadcasts.
- **Progress Indicators & Live Logs:** Streaming build logs, job progress, or notifications in real time without polling.

---

## 4. Pros, Cons & When NOT to Use WebSockets

### Pros
- **True Full-Duplex (Bidirectional):** Eliminates constant client HTTP polling loops; server and client can push frames simultaneously.
- **HTTP-Compatible & Firewall-Friendly:** Handshakes run over standard ports **`80` / `443`** (`ws://` / `wss://`), which corporate and public firewalls almost never block (unlike custom raw TCP ports).

### Cons
- **Proxy Complexity (Layer 7 Proxies):** Because `Upgrade` is hop-by-hop, a Layer 7 reverse proxy must understand WebSockets — terminating the client's socket, opening a separate WebSocket connection to the upstream backend, and forwarding frames across both.
- **Idle Timeouts & `ping` / `pong` Heartbeats:** Long-lived connections can sit quiet for minutes, causing middle routers, NAT tables, or proxies to silently drop connection state. WebSocket implementations send periodic **`ping` / `pong`** control frames to keep the TCP connection alive. (Browser JavaScript cannot send pings itself; the server usually sends them and the browser replies automatically.)
- **Stateful & Harder to Horizontally Scale:** Normal stateless HTTP requests can hit any backend instance behind a load balancer. With WebSockets, each client stays pinned to one server for the life of its connection (both Layer 4 and WebSocket-aware Layer 7 load balancers handle this). Connections are hard to rebalance, and you need a Pub/Sub backplane (like Redis) to broadcast messages across multiple backend instances. (Sticky sessions are needed if a library also falls back to HTTP polling.)
- **Extra Connection Bookkeeping:** Servers must actively prune closed/dead sockets and manage concurrent file descriptors.

> [!tip] Rule of Thumb: Do you actually need bidirectional?
> Only choose WebSockets if **both** client and server need high-frequency two-way messaging over one connection. If you only need the **server to push updates to the client** (such as AI token streaming, notifications, or live feeds), **Server-Sent Events (SSE)** or **Long Polling** stay pure HTTP — making proxies, load balancing, and auto-reconnection dramatically simpler.

---

## 5. Hands-On Lab — Multi-User Chat App (`websocket` + Browser)

In this lab, one central Node.js server accepts WebSocket upgrades from multiple browser tabs and broadcasts every chat message and connection event to all connected clients.

### 5.1 Node.js WebSocket Server

Using Node's built-in `http` module wrapped with the `websocket` npm package (`npm install websocket`, save as `server.mjs`, run with `node server.mjs`):

```javascript
import http from "node:http";
import { server as WebSocketServer } from "websocket";

let connections = [];

// 1. Create standard HTTP server (WebSocket handshake starts as HTTP/1.1)
const httpServer = http.createServer();

// 2. Wrap HTTP server to handle WebSocket Upgrade requests
const websocket = new WebSocketServer({
  httpServer,
});

httpServer.listen(8080, "127.0.0.1", () => {
  console.log("Server listening on 127.0.0.1:8080");
});

// 3. Fires ONLY when a client sends a valid WebSocket Upgrade request
websocket.on("request", (request) => {
  // Toy demo: accepts any origin. In production, check request.origin first!
  const connection = request.accept(null, request.origin);
  const userId = connection.socket.remotePort; // Unique client ephemeral port!

  connections.push(connection);

  // Notify every active client that a new user joined
  for (const c of connections) {
    if (c.connected) {
      c.send(`User ${userId} just connected.`);
    }
  }

  // Broadcast incoming chat messages to all connected users
  connection.on("message", (message) => {
    for (const c of connections) {
      if (c.connected) {
        c.send(`User ${userId} says: ${message.utf8Data}`);
      }
    }
  });

  // Clean up closed connections so stale sockets don't accumulate
  connection.on("close", () => {
    connections = connections.filter((c) => c.connected);
  });
});
```

**Two subtle backend takeaways from this demo:**
- **Identifying clients by `remotePort`:** Because every browser tab establishes its own TCP 4-tuple, its **source (ephemeral) port** uniquely identifies that socket on localhost without needing auth setup in a toy demo.
- **The Stale-Socket Bug Caught Live (`19:25–20:55`):** In the initial code without `if (c.connected)` and `'close'` cleanup, closing one browser tab (`ws.close()`) left a disconnected entry (`connected: false`) inside `connections`, breaking/stalling broadcasts and wasting loop iterations. Filtering closed sockets on `'close'` (or storing active sockets in a `Set` / `Map`) keeps the broadcast clean.

### 5.2 Browser DevTools Client Test

Open 2 or 3 browser tabs, open DevTools Console in each, and run:

```javascript
// Establish WebSocket handshake to ws://127.0.0.1:8080
const ws = new WebSocket("ws://127.0.0.1:8080");

// Listen for server-pushed messages (must wire before messages arrive!)
ws.onmessage = (event) => {
  console.log(`Received: ${event.data}`);
};

// Send messages from any tab -> broadcast to all open tabs
// Run these lines one at a time, after the connection is open
// (calling send() while still CONNECTING throws an InvalidStateError)
ws.send("Hi everyone!");

// Test graceful disconnect from one tab
ws.close();
```

*(Note: Just like in the lecture demo at `16:10`, if you register `ws.onmessage` **after** `new WebSocket(...)` already finished connecting and received the initial `"User ... just connected"` push, you can miss that first frame — always wire event listeners immediately after instantiating `new WebSocket(...)`!)*

---

## 6. Interview Q&A & Glossary

### High-Frequency Interview Questions

- **Why didn't browsers just give JavaScript raw TCP sockets instead of inventing WebSockets?**
  Allowing any webpage to open arbitrary raw TCP sockets would let malicious scripts probe internal networks or speak raw protocols like SMTP, SSH, or Redis. WebSockets enforces an **HTTP `Upgrade` handshake + Origin check** so the server explicitly opts in before switching the TCP socket to WebSocket framing.
- **What HTTP status code completes a WebSocket handshake, and what role does `Sec-WebSocket-Accept` play?**
  **`101 Switching Protocols`**. The server computes `Sec-WebSocket-Accept` by hashing the client's `Sec-WebSocket-Key` concatenated with the RFC 6455 GUID using SHA-1 + Base64, proving the server truly understands the WebSocket protocol.
- **Why couldn't WebSockets exist on HTTP/1.0?**
  HTTP/1.0 closed the TCP connection after every single request/response. WebSockets relies on HTTP/1.1's **persistent connection** model so the TCP socket stays open after the `101` response.
- **Why do WebSocket apps send `ping` and `pong` frames?**
  Intermediate NAT gateways, proxies, and routers silently drop idle TCP mappings if no traffic flows for a while. Periodic `ping`/`pong` heartbeats keep the connection alive and detect half-open dead clients quickly.
- **Why are WebSockets harder to horizontally scale than REST APIs, and when should you pick SSE instead?**
  WebSockets are **stateful** — clients stay pinned to one server's socket, so connections are hard to rebalance and you need a Pub/Sub bus (e.g., Redis) to fan out messages across servers. If you only need **server → client** pushes (notifications, AI token streaming, live feeds), **SSE** stays plain HTTP (although it is also a long-lived connection) and auto-reconnects natively.

### Glossary

- **`ws://` / `wss://`:** WebSocket URI schemes — plaintext over TCP (`ws://`) and TLS-encrypted over TCP (`wss://`).
- **`101 Switching Protocols`:** HTTP response code confirming the TCP socket has switched from HTTP to WebSocket framing.
- **Hop-by-Hop Header:** Header like `Upgrade` or `Connection` intended only for the immediate next network hop/proxy rather than forwarded blindly end-to-end.
- **`Sec-WebSocket-Key` / `Sec-WebSocket-Accept`:** Challenge-response handshake headers proving both endpoints speak RFC 6455 WebSockets.
- **Subprotocol (`Sec-WebSocket-Protocol`):** Optional application-level protocol name negotiated during handshake (e.g., `chat`, `graphql-ws`).
- **Full-Duplex:** Communication mode where client and server can transmit independently and simultaneously over the same channel.
- **`ping` / `pong` Frames:** Built-in WebSocket control frames used as keep-alive heartbeats and dead-peer checks.

---

## 7. References

- [RFC 6455 — The WebSocket Protocol](https://www.rfc-editor.org/rfc/rfc6455)
- [MDN Web Docs — The WebSocket API](https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API)
