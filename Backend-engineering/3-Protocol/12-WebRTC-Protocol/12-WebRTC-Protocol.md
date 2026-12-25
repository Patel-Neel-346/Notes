---
title: WebRTC — NAT Types, STUN, TURN, ICE, SDP Signaling & Browser P2P Lab
tags:
  - backend-engineering
  - networking
  - webrtc
  - udp
  - nat
  - stun
  - turn
  - ice
  - sdp
  - p2p
type: technical-note
status: active
source: Hussein Nasser — Backend Engineering Course · WebRTC Deep Dive
related:
  - "[[Backend-engineering/3-Protocol/4-UDP-Protocol/4-UDP-Protocol|4. UDP Protocol]]"
  - "[[Backend-engineering/3-Protocol/7-WebSockets-Protocol/7-WebSockets-Protocol|7. WebSockets Protocol]]"
  - "[[Backend-engineering/3-Protocol/13-GraphQL-Protocol/13-GraphQL-Protocol|13. GraphQL Internals]]"
  - "[[Backend-engineering/3-Protocol/3-IP-Protocol/3-IP-Protocol|3. IP Protocol]]"
  - "[[Backend-engineering/3-Protocol/11-gRPC-Protocol/11-gRPC-Protocol|11. gRPC Protocol]]"
  - "[[networking/WebRTC|WebRTC (Networking Quick Note)]]"
---

# 📹 WebRTC — Peer-to-Peer Media & Data Through NAT, STUN, TURN & ICE

**WebRTC (Web Real-Time Communication)** is an open standard built directly into web browsers and mobile platforms that gives applications a clean API (`RTCPeerConnection`) for **ultra-low-latency peer-to-peer (P2P)** audio, video, and arbitrary data communication, normally over **UDP** (it can fall back to TCP/TLS on networks that block UDP).

### Quick Mental Model

- **Why P2P over UDP?** Routing real-time video/audio through a central server adds extra network hops plus proxy TLS termination/re-encryption delay. Connecting Peer A directly to Peer B over **UDP** achieves the shortest, lowest-latency path.
- **Why isn't WebRTC effortless?** Most devices sit behind home/corporate **NAT routers** without public IPs. WebRTC relies on **STUN** (to discover your public `IP:Port`), **TURN** (relay fallback when strict Symmetric NAT blocks P2P), **ICE** (collecting all reachable path candidates), and **SDP** (a metadata string exchanged via **Signaling**).
- **The signaling paradox:** Yes — you need a temporary out-of-band channel (usually **WebSockets** or HTTP) to exchange SDP strings *first*, solely so both peers can establish a far faster direct P2P connection afterward.

### Topics Covered

- **§1.** WebRTC Overview — Finding the Optimal Peer-to-Peer Path (`00:00–09:05`)
- **§2.** Network Address Translation (NAT) & The 4 NAT Types (`09:50–24:55`)
- **§3.** STUN vs. TURN — Traversing NAT & When P2P Fails (`25:00–33:40`)
- **§4.** ICE Candidates, SDP Format & Signaling (`33:45–45:25`)
- **§5.** Hands-On Lab — Browser-to-Browser DataChannel Chat in DevTools (`45:25–58:50`)
- **§6.** Pros, Cons & Why Group Calls Break Pure P2P Mesh (`59:00–1:03:00`)
- **§7.** Beyond Basics — `getUserMedia`, `addIceCandidate`, ICE Config & `coturn` (`1:03:00–1:07:45`)
- **§8.** Interview Q&A & Glossary

---

## 1. WebRTC Overview — Direct Peer-to-Peer Over UDP

![WebRTC Overview](images/webrtc-overview.png)
*Figure 1: Peer A (`A1, A2, A3`) and Peer B (`B1, B2, B3`) gather reachable network candidates, security params, and media codecs — then pick the shortest optimal path (`A1 ↔ B2`).*

1. **Peer A** asks: *"What are all the ways the outside world can reach me (`A1`, `A2`, `A3`), and what encryption & media codecs do I support?"* It bundles this into an **Offer** (an **SDP** string).
2. **Peer B** gathers its own reachable interfaces (`B1`, `B2`, `B3`), security parameters, and media options.
3. **Signaling:** A sends its Offer string to B over any temporary channel (WebSockets, HTTP `fetch`, QR code, or even WhatsApp). B computes an **Answer** string and sends it back to A.
4. Once both sides have each other's SDP, signaling is no longer needed — A and B negotiate the shortest working path (`A1 ↔ B2`) and stream directly over **UDP**.

> [!note] Encryption is mandatory
> WebRTC traffic is always encrypted: audio/video uses **SRTP** (keys set up through a **DTLS** handshake), and DataChannels use **SCTP over DTLS**. Even a TURN relay only forwards encrypted bytes.

---

## 2. Network Address Translation (NAT) & The 4 NAT Types

To understand why WebRTC needs STUN, TURN, and ICE, you first have to understand **NAT** (`Network Address Translation`).

### 2.1 How Outbound & Inbound NAT Translation Works

![NAT Translation Flow](images/nat-translation-flow.png)
*Figure 2: Router (`10.0.0.1` LAN / `5.5.5.5` WAN) translates `10.0.0.2:8992` to `5.5.5.5:3333`, saves the mapping in its NAT table, and rewrites the `200 OK` reply back to `10.0.0.2:8992`.*

- Devices on Wi-Fi/LAN have **private IPs** (`10.0.0.2`) that cannot be routed on the public internet; only your **router** holds a **public IP** (`5.5.5.5`). (With carrier-grade NAT, even the router may not have a truly public IP.)
- When `10.0.0.2` wants to reach `4.4.4.4:80`:
  1. Subnet mask (`255.255.255.0` bitwise `AND`) shows `4.4.4.4` is outside the LAN, so the OS sends the packet to the **Default Gateway** (`10.0.0.1`), using ARP to find the gateway's MAC address for the Layer 2 frame.
  2. Router swaps `Source IP:Port` (`10.0.0.2:8992`) → (`5.5.5.5:3333`), records `(10.0.0.2:8992 ↔ 5.5.5.5:3333 ↔ 4.4.4.4:80)` in its **NAT Table**, and forwards the packet.
  3. When `4.4.4.4:80` replies to `5.5.5.5:3333`, the router looks up port `3333` in its NAT Table and forwards the reply back to `10.0.0.2:8992`.

### 2.2 The 4 NAT Types (And Which Ones Allow P2P)

Routers enforce different security rules on *who* is allowed to send packets back into an open `External IP:Port` mapping (`5.5.5.5:3333`). *(Note: real router implementations vary. These four names are the classic model from the original STUN RFC 3489; RFC 4787 describes NATs more precisely by their mapping and filtering behavior.)*

#### 1. One-to-One NAT (Full Cone NAT) — WebRTC Friendly ✅
![Full Cone NAT](images/nat-full-cone.png)
*Figure 3: Any external host (`4.4.4.4:80`, `3.3.3.3:22`, `3.3.3.3:8080`, `9.8.1.2:23`) targeting `5.5.5.5:3333` is forwarded straight to `10.0.0.2:8992` without checking the sender.*

- Once an external `IP:Port` (`5.5.5.5:3333`) is mapped in the NAT table, **anyone** on the internet can send traffic to it.
- Ideal for P2P: if a STUN server reveals you are `5.5.5.5:3333`, any peer worldwide can connect immediately.

#### 2. Address Restricted NAT — WebRTC Friendly ✅
![Address Restricted NAT](images/nat-address-restricted.png)
*Figure 4: `4.4.4.4` and `3.3.3.3` pass (even on port `22`) because `10.0.0.2` previously communicated with those IP addresses; `9.8.1.2` is blocked.*

- Router allows inbound packets to `5.5.5.5:3333` **only if the internal host has already sent a packet to the sender's IP** (the port does not need to match).

#### 3. Port Restricted NAT — WebRTC Friendly ✅ (With Simultaneous Hole Punching)
![Port Restricted NAT](images/nat-port-restricted.png)
*Figure 5: `4.4.4.4:80` and `3.3.3.3:8080` pass because both IP and Port exist in the NAT table; `3.3.3.3:22` and `9.8.1.2:23` are dropped.*

- Router allows inbound packets **only if `10.0.0.2` previously sent outbound traffic to that exact `Sender IP AND Sender Port`**.
- Works with WebRTC as long as **both peers actively send packets toward each other's STUN-discovered `IP:Port`** (hole punching) so both routers whitelist each other in their NAT tables.

#### 4. Symmetric NAT — Breaks STUN / Forces TURN ❌
![Symmetric NAT](images/nat-symmetric.png)
*Figure 6: Only the exact 4-tuple `(4.4.4.4:80 ↔ 5.5.5.5:3333)` matches that specific mapping; packets from any other IP/port — even `3.3.3.3:8080` on another row — are rejected.*

- The strictest NAT: each destination `(Dest IP, Dest Port)` gets a dedicated external port mapping tied exclusively to that exact remote `IP:Port`.
- **Why Symmetric NAT kills STUN P2P:** Talking to a STUN server creates a mapping locked *only* to the STUN server's IP:Port. Sending that `5.5.5.5:3333` address to Peer B won't let Peer B reach you — your router drops Peer B's packets!
- **Nuance:** if only *one* side is Symmetric and the other is Full Cone or Address Restricted, ICE can often still connect directly (it learns the new port from the incoming packet, a *peer-reflexive* candidate). Symmetric ↔ Symmetric, or Symmetric ↔ Port Restricted, usually needs TURN.

---

## 3. STUN & TURN — Traversing NAT

### 3.1 STUN (Session Traversal Utilities for NAT)

![STUN Request and Response](images/stun-request-response.png)
*Figure 7: Client asks STUN server (`9.9.9.9:3478`) "Who am I?" — STUN reads the router's translated source (`5.5.5.5:3333`) and writes it inside the response payload (the `XOR-MAPPED-ADDRESS` attribute) so the client learns its public endpoint.*

- **Default ports:** `3478` (`stun:`), or `5349` over TLS (`stuns:`).
- **Why STUN is virtually free:** A STUN server simply reads the packet's outer `Source IP:Port` and echoes `"You are 5.5.5.5:3333"` inside the response payload — lightweight enough to run in a tiny container (which is why Google hosts public STUN servers free of charge).

![STUN When It Works](images/stun-when-it-works.png)
*Figure 8: Under Full Cone / Restricted NATs, both peers learn their public `IP:Port` from STUN, exchange them via signaling, and connect directly P2P over the shortest low-latency path.*

![STUN When It Fails](images/stun-when-it-fails.png)
*Figure 9: When Peer B sits behind a Symmetric NAT, its `7.7.7.7:4444` mapping was opened strictly for the STUN server — direct P2P packets from `5.5.5.5:3333` are rejected (`NOPE!`).*

### 3.2 TURN (Traversal Using Relays Around NAT)

![TURN Relay Architecture](images/turn-relay-architecture.png)
*Figure 10: When Symmetric NAT blocks direct P2P, both peers connect outbound to a TURN server, which relays traffic back and forth.*

- **How TURN works:** Both peers open outbound NAT-friendly connections to a **TURN relay server** (e.g., open-source **coturn**), and all traffic routes through the TURN server. (Strictly, only one side needs to allocate a relay address; the other can send to it directly. TURN can be reached over UDP, TCP or TLS.)
- **Cost reality:** Unlike lightweight STUN, **100% of audio, video, and data bytes pass through your TURN server** — costing bandwidth, public IPs, and compute. That is why TURN servers are private, credential-protected (`username` + `credential`), and never offered freely for unbounded production traffic.

---

## 4. ICE, SDP & Signaling

### 4.1 ICE (Interactive Connectivity Establishment)
Because neither peer knows upfront whether they share the same Wi-Fi LAN, sit behind Full Cone NAT, or sit behind Symmetric NAT, **ICE** gathers **every possible reachable endpoint** (**ICE Candidates**):
- **Host Candidates:** Local private IPv4/IPv6 addresses (fastest path if both devices share the same LAN/subnet).
- **Server-Reflexive (`srflx`) Candidates:** Public `IP:Port` pairs discovered via **STUN**.
- **Relayed Candidates:** Public `IP:Port` allocated on a **TURN** server as fallback.
- **Peer-Reflexive (`prflx`) Candidates:** Addresses discovered later, during connectivity checks.

ICE then pairs local and remote candidates, tests each pair with STUN connectivity checks, and picks the highest-priority pair that works (direct paths are preferred over relays).

Collecting ICE candidates (**ICE gathering**) takes measurable network time — sending an SDP before gathering finishes leaves an incomplete offer, unless you send the remaining candidates afterwards (**Trickle ICE**, see §7).

### 4.2 SDP (Session Description Protocol)
**SDP** is not a wire transport protocol — it is a plain-text **description format** (`key=value` lines such as `a=candidate:...`, media codecs, transport profiles, and the DTLS certificate fingerprint) containing everything a peer needs to connect to you.
- Custom platforms like **Discord** modify/customize SDP fields to route audio through their own voice relay servers.
- **Security note — Local IP Exposure & NAT Slipstreaming:** Host candidates originally put raw private LAN IPs inside SDP, which any web page could read. Security researcher Samy Kamkar's **NAT Slipstreaming** attack (abusing router Application Layer Gateway / ALG behavior to expose internal LAN ports) showed one way such information can be abused. Modern browsers now obfuscate local host candidates with **mDNS `.local` addresses** unless media permissions are granted.

### 4.3 Signaling (`Offer` ↔ `Answer`)
WebRTC leaves **Signaling** completely up to you — WebSockets (`Socket.IO`), HTTP POST, QR codes, or WhatsApp:

```mermaid
sequenceDiagram
    participant A as Peer A (Offerer)
    participant Sig as Signaling Channel (e.g. WebSocket)
    participant B as Peer B (Answerer)

    Note over A: createOffer -> setLocalDescription (starts ICE gathering)
    A->>Sig: Send SDP Offer
    Sig->>B: Deliver SDP Offer
    Note over B: setRemoteDescription(offer) -> createAnswer -> setLocalDescription (starts ICE gathering)
    B->>Sig: Send SDP Answer
    Sig->>A: Deliver SDP Answer
    Note over A: setRemoteDescription(answer)
    A->>B: Direct P2P UDP Media & RTCDataChannel
    B->>A: Bidirectional P2P Replies (Signaling no longer needed)
```

---

## 5. Hands-On Lab — Browser DevTools Chat (`RTCDataChannel`)

You can run two-way P2P chat across **two browser tabs** right inside Chrome DevTools Console without any backend or NPM packages.

> [!note]
> No `iceServers` are configured here, so only host candidates are gathered. This works on one machine or LAN, not across the internet (add a STUN server as in §7).

### Tab 1 — Peer A (Initiator / Offerer)
```javascript
const lc = new RTCPeerConnection();
const dc = lc.createDataChannel("channel");

dc.onmessage = (e) => console.log("Just got a message: " + e.data);
dc.onopen = () => console.log("Connection OPEN!");

// Fires each time a new ICE candidate is discovered -> reprint full Offer SDP
lc.onicecandidate = () => {
  console.log("NEW ICE Candidate! Reprinting SDP Offer:");
  console.log(JSON.stringify(lc.localDescription));
};

lc.createOffer()
  .then((offer) => lc.setLocalDescription(offer))
  .then(() => console.log("Local offer description set!"));
```
1. Wait for ICE candidates to finish printing, then **copy the last printed JSON string** (`offer`) from Tab 1.

### Tab 2 — Peer B (Receiver / Answerer)
```javascript
// Paste the JSON string copied from Tab 1 here:
const offer = /* PASTE_OFFER_JSON */;

const rc = new RTCPeerConnection();

rc.onicecandidate = () => {
  console.log("NEW ICE Candidate! Reprinting SDP Answer:");
  console.log(JSON.stringify(rc.localDescription));
};

// Receiver does NOT call createDataChannel; it receives Peer A's channel via event
rc.ondatachannel = (e) => {
  rc.dc = e.channel;
  rc.dc.onmessage = (msg) => console.log("New message from Peer A: " + msg.data);
  rc.dc.onopen = () => console.log("Connection OPEN!");
};

rc.setRemoteDescription(offer)
  .then(() => console.log("Offer set!"))
  .then(() => rc.createAnswer())
  .then((answer) => rc.setLocalDescription(answer))
  .then(() => console.log("Answer created & set!"));
```
2. Copy the **last printed JSON string** (`answer`) from Tab 2, paste it back into **Tab 1**, and finish the handshake:

```javascript
// Run in Tab 1 (Peer A):
const answer = /* PASTE_ANSWER_JSON */;
lc.setRemoteDescription(answer);

// Both consoles log "Connection OPEN!" -> now chat directly P2P:
dc.send("Yo Peer B, what up?");
```
And from **Tab 2 (Peer B)**:
```javascript
rc.dc.send("Fine, what about you?");
```

---

## 6. Pros, Cons & Why Group Calls Break Pure P2P Mesh

### Pros
- **Fastest Possible Path (Lowest Latency):** Direct Peer-to-Peer UDP avoids extra server relays, TLS termination, and re-encryption hops.
- **Great for High-Bandwidth Media:** Built specifically for streaming camera video and microphone audio smoothly over UDP.
- **Standardized Browser API:** Built natively into browsers — works across browsers, mobile apps, and IoT without proprietary plugins.

### Cons & Scaling Reality
- **TURN Servers Are Costly:** Relayed traffic under Symmetric NAT consumes real bandwidth, IP addresses, and server infrastructure.
- **P2P Mesh Collapses With Multiple Participants:**
  - In a pure P2P mesh, every participant must open a separate peer connection to *every other* participant ($\frac{N(N-1)}{2}$ links; a 100-person room requires ~4,950 peer connections, with each person uploading 99 copies of their video!).
  - **Real-world fix (e.g., Discord):** Large group calls abandon pure P2P mesh and route everyone into a centralized media server (**SFU — Selective Forwarding Unit** or custom voice servers) so each client uploads **1** stream to the server and downloads the others' streams from it. An SFU only **forwards** streams; a server that **mixes** them into one is called an **MCU**.

---

## 7. Beyond Basics — Media Tracks, Trickle ICE & `coturn`

- **Sending Camera & Mic Instead of Text:** Call `navigator.mediaDevices.getUserMedia({ video: true, audio: true })` to obtain a `MediaStream`, then push tracks into the connection with `lc.addTrack(track, stream)` — the exact same ICE/SDP handshake connects the video! Add tracks **before** creating the offer (adding later requires renegotiation), and receive them on the other side with `pc.ontrack`.
- **Late / Trickle Candidates (`addIceCandidate`):** In production apps using WebSockets, instead of waiting for *all* ICE candidates before sending the SDP, send the initial SDP immediately and forward each `e.candidate` from `onicecandidate` as it arrives; the remote peer merges it live via `pc.addIceCandidate(candidate)` (call it only after `setRemoteDescription` has been applied).
- **Configuring STUN & Authenticated TURN (`coturn`):**
  ```javascript
  const pc = new RTCPeerConnection({
    iceServers: [
      { urls: "stun:stun.l.google.com:19302" },
      {
        urls: "turn:turn.example.com:3478",
        username: "webrtc-user",
        credential: "secret-password",
      },
    ],
  });
  ```
  - You can self-host both STUN and TURN cleanly using the open-source **`coturn`** project.

---

## 8. Interview Q&A & Glossary

### High-Frequency Interview Questions

- **Why does WebRTC still require a signaling server (like WebSockets) if it is peer-to-peer?**
  Two browsers behind separate NAT routers have no idea what public `IP:Port`, codecs, or encryption parameters the other peer uses. A temporary signaling channel exchanges those **SDP Offer & Answer** strings *once* so both peers can connect directly over UDP afterward.
- **What is the difference between STUN and TURN?**
  **STUN** is a cheap, stateless helper that tells a client its public `IP:Port` behind NAT so peers can connect directly P2P. **TURN** is a bandwidth-heavy relay server used as a fallback when direct P2P fails (most commonly under **Symmetric NAT**).
- **Why does Symmetric NAT break STUN-based direct P2P?**
  Under Symmetric NAT, the external port mapping created when talking to the STUN server is locked strictly to the **STUN server's IP and port** — incoming packets from any other peer are rejected by the router.
- **Why can't pure P2P WebRTC scale to a 100-person video call?**
  A full P2P mesh forces each user to upload separate streams to all 99 other users ($O(N^2)$ connections total). Group platforms route clients through a centralized media server (such as an **SFU**) so each client only connects to the server ($O(N)$).
- **What is inside an SDP, and why must you wait for `onicecandidate` before copying it in a manual demo?**
  SDP contains media capabilities, security fingerprints, and reachable network **ICE candidates**. Candidates are discovered asynchronously (**trickling**), so copying the SDP too early leaves out STUN/host addresses.

### Glossary

- **NAT (Network Address Translation):** Router mechanism mapping internal private `IP:Port` pairs to public `IP:Port` pairs.
- **Symmetric NAT:** Strict NAT tying each external mapping exclusively to one specific `(Dest IP, Dest Port)` 4-tuple.
- **STUN:** Protocol/server used to discover a peer's NAT-mapped public `IP:Port` (`3478` / `5349`).
- **TURN:** Relay server forwarding media/data between peers when firewalls or Symmetric NAT block direct P2P (`coturn`).
- **ICE / ICE Candidate:** Framework and candidate address list (Host LAN, STUN `srflx`, TURN `relay`) tested to find the best P2P path.
- **SDP (Session Description Protocol):** Key-value text format carrying ICE candidates, codecs, and security metadata during Offer/Answer negotiation.
- **Signaling:** Out-of-band transport (e.g., WebSockets) used to exchange SDP Offers, Answers, and trickled ICE candidates.
- **`RTCDataChannel`:** WebRTC API for low-latency P2P arbitrary text/binary messages alongside audio/video streams.

---

## 9. References

- [MDN Web Docs — WebRTC API](https://developer.mozilla.org/en-US/docs/Web/API/WebRTC_API)
- [RFC 8445 — Interactive Connectivity Establishment (ICE)](https://www.rfc-editor.org/rfc/rfc8445)
- [RFC 8489 — STUN](https://www.rfc-editor.org/rfc/rfc8489)
- [RFC 8656 — TURN](https://www.rfc-editor.org/rfc/rfc8656)
- [RFC 8838 — Trickle ICE](https://www.rfc-editor.org/rfc/rfc8838)
- [coturn — Open Source TURN and STUN Server](https://github.com/coturn/coturn)
