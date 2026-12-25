---
title: TLS (Transport Layer Security) — TLS 1.1, 1.2, 1.3, Key Exchange & Record Encryption
tags:
  - backend-engineering
  - networking
  - tls
  - https
  - cryptography
  - diffie-hellman
  - rsa
  - forward-secrecy
  - pki
type: technical-note
status: active
source: Hussein Nasser — Backend Engineering Course · Transport Layer Security (TLS) + Protocol Reference
related:
  - "[[Backend-engineering/3-Protocol/5-TCP-Protocol/5-TCP-Protocol|5. TCP Protocol]]"
  - "[[Backend-engineering/3-Protocol/7-WebSockets-Protocol/7-WebSockets-Protocol|7. WebSockets Protocol]]"
  - "[[Backend-engineering/3-Protocol/4-UDP-Protocol/4-UDP-Protocol|4. UDP Protocol]]"
  - "[[Backend-engineering/3-Protocol/2-OSI-Model/1-OSI-Model|2. OSI Model]]"
  - "[[Backend-engineering/2-Communication-patterns/6-HTTP3-and-QUIC/1.HTTP3-and-QUIC|HTTP/3 & QUIC]]"
---

# 🔐 Transport Layer Security (TLS) — Encryption, Key Exchange & Versions

**Transport Layer Security (TLS)** is the cryptographic standard that secures communication between two parties over an untrusted network. Without TLS, any router, ISP, or compromised Wi-Fi access point sitting between client and server can read and tamper with plaintext IP/TCP payloads.

Although TLS works underneath **any** Layer 7 protocol (HTTP, gRPC, PostgreSQL, SMTP, WebSockets), it is most commonly seen in **HTTPS** (`HTTP over TLS`, default port `443`).

### Quick Mental Model

- **Where TLS sits in OSI:** Debated between Layer 5 (Session) and Layer 6 (Presentation). Practically, TLS pairs naturally with **Layer 5 (Session)** because it maintains stateful cryptographic session keys alongside the TCP socket file descriptor — while encrypting everything coming down from **Layer 7** before it hits TCP segments.
- **Two goals of the TLS Handshake:**
  1. **Authenticate the server** (prove `google.com` really is `google.com` using X.509 Certificates & PKI).
  2. **Safely establish a shared Symmetric Key** without ever sending that raw key in plaintext across the wire.
- **Two-phase cryptography:** **Asymmetric crypto** (RSA / ECDSA / Diffie-Hellman) is used *only* during the handshake for identity and key agreement because it is slow; **Symmetric AEAD crypto** (AES-GCM / ChaCha20-Poly1305) encrypts *all actual HTTP data* because it is blazingly fast.

### Topics Covered

- **§1.** Vanilla HTTP vs. HTTPS — Why Plaintext Fails (`00:00–06:25`)
- **§2.** How Keys Encrypt & Decrypt Data — Symmetric vs. Asymmetric & AEAD (`06:25–09:40`)
- **§3.** Authentication (PKI), SNI & Session Extensions (`08:15–09:40`)
- **§4.** TLS 1.0 & TLS 1.1 — Legacy Algorithms & Why They Were Deprecated (`02:15–02:30`)
- **§5.** TLS 1.2 — 2-RTT Handshake, RSA Key Exchange, Heartbleed & Forward Secrecy (`09:40–18:15`)
- **§6.** Diffie-Hellman (`DH` & `ECDHE`) — The Key Exchange Math & Algorithm (`18:15–21:50`)
- **§7.** TLS 1.3 — 1-RTT Handshake, HKDF Key Schedule & `0-RTT` (`21:50–26:45`)
- **§8.** Version Comparison (`TLS 1.1` vs. `1.2` vs. `1.3`), Interview Q&A & Glossary

---

## 1. Vanilla HTTP vs. HTTPS

![HTTP vs HTTPS](images/http-vs-https.png)
*Figure 1: Plain HTTP (port 80) leaks raw requests and HTML responses to anyone on the path; HTTPS (port 443) runs a TLS handshake first to establish a shared symmetric key.*

### Plain HTTP (Port `80`)
1. Client opens a TCP 3-way handshake (`SYN` → `SYN-ACK` → `ACK`).
2. Client sends plaintext `GET / HTTP/1.1` wrapped in TCP segments and IP packets.
3. Server responds with plaintext headers and HTML body (`<html>...`).
4. **Problem:** Every router and ISP between client and server can read and modify both the request and response.

### HTTPS — HTTP over TLS (Port `443`)
1. Client opens a TCP 3-way handshake.
2. **TLS Handshake:** Client and server verify identity and agree on a shared **Symmetric Key** (the golden key) without exposing it to eavesdroppers.
3. **Encrypted Data:** Client encrypts `GET /` with the symmetric key; only the server can decrypt it, execute it, encrypt the HTML response with the symmetric key, and send it back.

---

## 2. How Data Is Encrypted & Decrypted Using Keys

TLS combines **asymmetric** and **symmetric** cryptography because each solves what the other cannot.

### 2.1 Asymmetric Cryptography (Public + Private Key Pair)
- **How it works:** Uses a mathematically linked key pair — a **Public Key** (shared openly inside the server's certificate) and a **Private Key** (kept strictly secret on the server).
  - *For encryption (legacy RSA key exchange):* Data encrypted with the Public Key can **only** be decrypted with the matching Private Key.
  - *For digital signatures (`RSA-PSS`, `ECDSA`, `Ed25519`):* Server signs handshake parameters with its **Private Key**; any client verifies the signature using the server's **Public Key**.
- **Why we don't encrypt HTTP payloads with it:** Asymmetric algorithms rely on heavy modular exponentiation or elliptic curve operations — encrypting a 16 KB JS bundle or video stream asymmetrically would crush server CPU and latency.

### 2.2 Symmetric Cryptography (Single Shared Key)
- **How it works:** Both client and server hold the **exact same secret key $K$**. Encryption and decryption rely on fast block/stream transformations and bitwise XOR operations, often hardware-accelerated on modern CPUs (`AES-NI`).
- **The Key Distribution Problem:** You cannot just send $K$ over the network in plaintext — any passive sniffer would grab it. Solving how to agree on $K$ over an insecure wire is the main job of the **TLS Handshake**.

### 2.3 How Actual Record Encryption & Decryption Works (`AEAD`)
Modern TLS (`1.2` modern suites and *all* of `1.3`) uses **AEAD (Authenticated Encryption with Associated Data)** ciphers — primarily **`AES-128-GCM`**, **`AES-256-GCM`**, or **`ChaCha20-Poly1305`**:

```mermaid
flowchart LR
    subgraph SENDER["Sender (Encrypt)"]
        PT["Plaintext HTTP Chunk"] --> AEAD_E["AEAD Encrypt\n(AES-GCM / ChaCha20-Poly1305)\nInputs: Traffic Key + Unique Nonce/IV + Header AAD"]
        AEAD_E --> OUT["Wire TLS Record:\nCiphertext + 16B Auth Tag"]
    end

    OUT -->|"TCP / IP"| IN["Wire TLS Record:\nCiphertext + 16B Auth Tag"]

    subgraph RECEIVER["Receiver (Decrypt)"]
        IN --> AEAD_D["AEAD Decrypt & Verify\nInputs: Same Traffic Key + Nonce/IV + Header AAD"]
        AEAD_D -->|"Tag Valid"| OK["Recovered Plaintext HTTP"]
        AEAD_D -->|"Tampered / Wrong Key"| ERR["Reject & Abort Connection"]
    end
```

1. **Per-Record Keystream + Nonce (IV):** The cipher combines the session traffic key with a unique **Nonce / IV** (in TLS 1.3, and in TLS 1.2's ChaCha20 suites, derived from a base IV XORed with the record sequence number; TLS 1.2's AES-GCM suites use a fixed salt plus an explicit per-record nonce) to generate a one-time keystream block, which is XORed with plaintext bytes. *(Using a unique nonce per record guarantees identical requests like `GET /` encrypt to completely different ciphertext every time.)*
2. **Authentication Tag (Integrity):** Simultaneously, GCM (`GMAC`) or `Poly1305` computes a **16-byte authentication tag** over both the ciphertext and the TLS record header (**Associated Data**).
3. **Decryption & Tamper Check:** The receiver reverses the XOR/block cipher using its matching directional traffic key and sequence-derived nonce, and **verifies the authentication tag**. If even 1 bit was flipped by an attacker, decryption fails immediately and TLS aborts the connection.

*(Note: TLS derives separate keys for client→server vs. server→client traffic so directional streams never reuse the same `(key, nonce)` pair.)*

---

## 3. Authentication (PKI), Certificates, Key Lifetimes (TTL) & SNI

Encryption alone without authentication still lets an active Man-in-the-Middle (MITM) pretend to be the server and agree on keys with you.

### 3.1 How Certificates & Key Pairs Are Created and Verified
1. **Generate Key Pair (`private.key` + Public Key):** Your server generates an asymmetric key pair (typically `ECDSA P-256` or `RSA-2048`). The **Private Key stays strictly on the server** and is never shared.
2. **Create a CSR & Prove Domain Ownership:** The server wraps its domain names (**SAN** — Subject Alternative Name, e.g., `api.example.com`) and Public Key into a **CSR (Certificate Signing Request)** and submits it to a **Certificate Authority (CA)** like Let's Encrypt or DigiCert. The CA verifies you control the domain (e.g., via ACME `HTTP-01` token or `DNS-01` TXT record).
3. **CA Signs the X.509 Certificate:** The CA signs `Domain + Public Key + NotBefore/NotAfter` using its **Intermediate CA Private Key**, issuing the **Leaf Certificate**.
4. **Client Verifies the Trust Chain at Handshake Time:**
   - Server sends `[Leaf Cert + Intermediate CA Cert]` during the TLS handshake.
   - Client verifies signatures upward: **Leaf Cert → Intermediate CA → Trusted Root CA** (Root CAs are pre-installed in your OS/browser trust store).
   - Client verifies the requested hostname matches the cert's `SAN`, current clock time lies between `NotBefore` and `NotAfter`, and the server proves it actually holds the Leaf **Private Key** (by signing the handshake transcript in `CertificateVerify` in TLS 1.3 / `ServerKeyExchange` in TLS 1.2 ECDHE).

### 3.2 Certificate TTL (Validity Window), Session Ticket TTL & Revocation
Every X.509 certificate has a fixed lifetime defined by **`NotBefore`** and **`NotAfter`** timestamps — effectively the certificate's **TTL**:

- **Why certificate TTLs keep shrinking:** Historically certificates lasted 2–3 years; the CA/Browser Forum limit for public certificates dropped from 398 days to **200 days** in March 2026, and drops to **100 days** in March 2027 and **47 days** in March 2029. **Let's Encrypt defaults to 90 days** (moving to [64 days in February 2027 and 45 days in February 2028](https://letsencrypt.org/2025/12/02/from-90-to-45.html)), and edge providers like Cloudflare renew edge certificates automatically, well before they expire.
  - **Smaller blast radius:** If a private key leaks, it stops being trusted much sooner.
  - **Automation over human error:** Short TTLs force automated renewal (`ACME` / `cert-manager`), preventing expired-cert outages.
- **Don't confuse the 3 different "TTLs" in HTTPS:**
  - **Certificate TTL (`NotBefore` → `NotAfter`):** How long browsers trust the server's signed identity certificate (days/months).
  - **TLS Session / PSK Ticket TTL:** How long a client can resume a session (`1-RTT` / `0-RTT`) without a full key exchange (commonly hours to ~1 day, at most 7 days in TLS 1.3; servers rotate Session Ticket Encryption Keys frequently to limit the damage to Forward Secrecy if one leaks).
  - **DNS Record TTL:** How long resolvers cache the domain's IP address (`A`/`AAAA`) or ACME `_acme-challenge` TXT validation records (seconds to hours).
- **Revoking a Certificate Before Its TTL Expires:**
  - If a server is compromised early, waiting 90 days for `NotAfter` is too long. CAs publish revocations via **CRL** (Certificate Revocation Lists) or **OCSP** (Online Certificate Status Protocol). OCSP is now optional for CAs, and Let's Encrypt [shut down its OCSP service in 2025](https://letsencrypt.org/2024/12/05/ending-ocsp.html) and relies on CRLs only.
  - **OCSP Stapling:** Instead of forcing the user's browser to contact the CA during every handshake (slow + leaks which site you are visiting), the **server** periodically fetches a short-TTL signed OCSP proof from the CA and "staples" it directly into the TLS handshake.

### 3.3 Important `ClientHello` Extensions
- **SNI (Server Name Indication):** One server IP often hosts dozens of HTTPS websites (`a.com`, `b.com`). Because TLS runs *before* HTTP headers (`Host: a.com`) are sent, the client puts the target hostname inside the `ClientHello` **SNI extension** so the server knows which TLS certificate to send back. Normal SNI is sent in **plaintext**, so observers can see which site you visit; **Encrypted Client Hello (ECH, [RFC 9849](https://www.rfc-editor.org/rfc/rfc9849))** fixes this where both sides support it.
- **ALPN (Application-Layer Protocol Negotiation):** Lets client and server agree on **`h2` (HTTP/2)** vs. **`http/1.1`** inside the TLS handshake so no extra round trip is needed afterward.
- **PSK (Pre-Shared Key) & Session Resumption:** If the client already completed a full handshake earlier, the server can issue a session ticket / PSK so future connections skip key negotiation and encrypt right away (**`0-RTT`**).

---

## 4. TLS 1.0 & TLS 1.1 — Why They Are Deprecated

Both **TLS 1.0 (1999)** and **TLS 1.1 (2006)** are officially deprecated (**RFC 8996**) and disabled in modern browsers, SDKs, and cloud load balancers.

### TLS 1.0 (1999)
- **Cipher suites & algorithms:** Relied on `RSA` static key exchange, `DES` / `3DES` / `RC4` / `AES-CBC`, and `MD5` + `SHA-1` HMACs.
- **Major flaws:**
  - Used **implicit chained IVs** in CBC mode (last ciphertext block of record $N$ became the IV of record $N+1$), enabling the **BEAST** chosen-plaintext attack.
  - **MAC-then-Encrypt** in CBC mode left room for padding-oracle attacks (the famous **POODLE** attack targeted SSL 3.0, and some faulty TLS implementations were also vulnerable).
  - `RC4` had statistical biases allowing plaintext recovery after many requests.

### TLS 1.1 (2006)
- **What it fixed over 1.0:** Replaced chained IVs with an **explicit random IV per record** inside CBC mode (defeating BEAST) and tightened padding error handling.
- **Why TLS 1.1 still failed and got deprecated:**
  - Still used **no AEAD ciphers** (`AES-GCM` and `ChaCha20-Poly1305` cipher suites are only available from TLS 1.2 onwards!).
  - Still depended on **CBC mode** (leaving it exposed to timing/padding-oracle variants like **Lucky13**) and weak **`MD5`/`SHA-1`** hashes in the handshake PRF and MACs.
  - Still permitted **static RSA key exchange** (no mandatory Forward Secrecy) and weak ciphers like `3DES` (**Sweet32**) and `RC4`.

---

## 5. TLS 1.2 — 2-RTT Handshake, RSA vs. ECDHE & Forward Secrecy

![TLS 1.2 RSA Handshake](images/tls-1-2-rsa-handshake.png)
*Figure 2: TLS 1.2 handshake using RSA key exchange (2 full round trips before encrypted `GET /` begins).*

TLS 1.2 (2008, RFC 5246) introduced **AEAD ciphers** (`AES-GCM`; `ChaCha20-Poly1305` was added later, in [RFC 7905](https://www.rfc-editor.org/rfc/rfc7905)) and **`SHA-256`**, making it secure **when configured strictly** — though it still allows legacy options and requires **2 Round Trips (2-RTT)** for a full handshake.

### 5.1 TLS 1.2 Step-by-Step (Static RSA Key Exchange Flow)
1. **Flight 1 (`ClientHello`):** Client sends TLS `1.2`, a 32-byte `ClientRandom`, SNI hostname, and supported **cipher suites** — each naming 4 algorithms, e.g. `TLS_RSA_WITH_AES_128_GCM_SHA256` *(Key Exchange = `RSA`, Auth = `RSA`, Bulk Cipher = `AES-128-GCM`, Hash/PRF = `SHA-256`)*.
2. **Flight 2 (`ServerHello` + `Certificate` + `ServerHelloDone`):** Server picks the cipher suite, sends `ServerRandom`, and sends its X.509 certificate containing the **RSA Public Key**.
3. **Flight 3 (`ClientKeyExchange` + `ChangeCipherSpec` + `Finished`):**
   - Client verifies the certificate chain.
   - Client generates a random **Pre-Master Secret** (yellow key), **encrypts it using the server's RSA Public Key**, and sends it to the server.
   - Client derives the **Master Secret** and symmetric session keys from `(Pre-Master Secret, ClientRandom, ServerRandom)` using TLS 1.2's PRF (`HMAC-SHA256`).
4. **Flight 4 (Server Decrypts + `ChangeCipherSpec` + `Finished`):**
   - Server uses its **RSA Private Key** to decrypt the Pre-Master Secret and derives the **identical symmetric session keys**.
   - Both sides confirm with an encrypted `Finished` MAC. Encrypted `GET /` begins!

*(If using modern **`TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256`** in TLS 1.2, Flight 2 adds `ServerKeyExchange` carrying an ephemeral Diffie-Hellman share signed by the server's RSA private key, and Flight 3 sends the client's DH public share instead of encrypting a pre-master secret under RSA.)*

### 5.2 The Fatal Flaw of Static RSA Key Exchange — No Forward Secrecy & Heartbleed
Even if TLS 1.2 uses `AES-256-GCM`, choosing **RSA for key exchange** creates a catastrophic long-term vulnerability (**"Harvest Now, Decrypt Later"**):

1. An ISP or attacker on a compromised router silently **records months of encrypted traffic** to disk (`ClientKeyExchange` + encrypted HTTP payloads). At the time, they cannot decrypt anything.
2. Months later, the server's **RSA Private Key leaks** — for example, via the famous **2014 OpenSSL Heartbleed** memory-read bug, which allowed attackers to dump chunks of server RAM containing the loaded private key.
3. With that single leaked Private Key, the attacker loops through every recorded `ClientKeyExchange` message from the past year, decrypts every session's Pre-Master Secret, derives every session's symmetric key, and **retroactively decrypts all historical traffic**!

**How industry responded:**
- Replace RSA key exchange with **Ephemeral Diffie-Hellman (`DHE` / `ECDHE`)**, achieving **Perfect Forward Secrecy (PFS)**.
- Shorten certificate lifetimes (e.g., 90 days or less via Let's Encrypt).

---

## 6. Diffie-Hellman Key Exchange (`DH` & `ECDHE`)

![Diffie-Hellman Key Exchange](images/diffie-hellman-key-exchange.png)
*Figure 3: Combining client private `x`, server private `y`, and public parameters `(g, n)` lets both sides compute the exact same symmetric key `g^(xy) mod n` without ever transmitting `x`, `y`, or the final key.*

Instead of having the client invent a secret and encrypt/mail it to the server, **Diffie-Hellman lets both parties independently compute the exact same shared secret over a public channel.**

### 6.1 Modular Exponentiation Algorithm (Classic DH)
1. **Public Parameters:** Both sides agree publicly on two numbers: a base generator $g$ and a huge prime modulus $n$ (often denoted $p$). Anyone watching the wire is allowed to know $g$ and $n$.
2. **Ephemeral Private Secrets:**
   - Client picks a fresh random secret integer $x$ (never sent over the network).
   - Server picks a fresh random secret integer $y$ (never sent over the network).
3. **Compute & Exchange Public Shares:**
   - Client computes $A = g^x \bmod n$ and sends $A$ over the wire.
   - Server computes $B = g^y \bmod n$ and sends $B$ over the wire.
4. **Compute the Shared Secret independently:**
   - Client takes server's $B$ and raises it to its secret $x$:
     $$S = B^x \bmod n = (g^y \bmod n)^x \bmod n = g^{xy} \bmod n$$
   - Server takes client's $A$ and raises it to its secret $y$:
     $$S = A^y \bmod n = (g^x \bmod n)^y \bmod n = g^{xy} \bmod n$$
5. **Key Derivation:** Both sides end up with the **identical secret $S = g^{xy} \bmod n$**, which is fed into a Key Derivation Function (KDF) to produce the symmetric traffic keys.

> [!caution] DH alone does not authenticate anyone
> A man-in-the-middle could run one DH exchange with the client and another with the server. That is why TLS has the server **sign** the handshake with its certificate's private key.

### 6.2 Why Attackers Can't Break It & Why `ECDHE` Is Faster
- **One-way trapdoor (Discrete Logarithm Problem):** Even though an attacker captures $g$, $n$, $A = g^x \bmod n$, and $B = g^y \bmod n$, solving for $x$ or $y$ when $n$ is a 2048-bit+ prime (due to the modulo wrapping around) is computationally infeasible.
- **Elliptic Curve Diffie-Hellman Ephemeral (`ECDHE`):** Uses elliptic-curve point multiplication (such as **`X25519`** or **`P-256`**) instead of huge integer powers. It delivers **equivalent security with much smaller keys** (e.g., 256-bit ECC $\approx$ 3072-bit RSA/DH), making handshakes much faster!
- **Why Forward Secrecy works:** Because $x$ and $y$ are **ephemeral** (fresh per connection and discarded from RAM as soon as the handshake finishes), stealing the server's long-term identity private key later **cannot** reconstruct past $x$, $y$, or $g^{xy} \bmod n$!
- **Post-quantum note:** A large enough quantum computer could break both classic DH and ECDH, so recorded traffic could be decrypted later. Major browsers and CDNs now use the hybrid group **`X25519MLKEM768`** (`X25519` + ML-KEM) with TLS 1.3 to protect against this.

---

## 7. TLS 1.3 — 1-RTT Handshake, HKDF & `0-RTT`

![TLS 1.3 Handshake](images/tls-1-3-handshake.png)
*Figure 4: TLS 1.3 collapses parameter negotiation and key share into the very first `ClientHello` flight, achieving a complete encrypted handshake in 1 RTT.*

TLS 1.3 (2018, **RFC 8446**) is a major redesign focused on **speed (1-RTT)** and **modern cryptography by default**.

### 7.1 What TLS 1.3 Removed vs. Enforced
- **Removed completely:** Static RSA key exchange, non-ephemeral DH, `CBC` block modes, `RC4`, `3DES`, `MD5`, `SHA-1`, TLS compression (CRIME), and insecure renegotiation.
- **Forward Secrecy by default:** Every full TLS 1.3 handshake uses **`ECDHE`** (e.g., `X25519`, `P-256`) or **`FFDHE`**. (The exceptions are resumption in the PSK-only mode `psk_ke` and `0-RTT` early data, which do not have forward secrecy.)
- **AEAD Ciphers Only:** Cipher suites no longer bundle key exchange or signature choices — they specify *only* the AEAD bulk cipher + HKDF hash:
  - `TLS_AES_128_GCM_SHA256`
  - `TLS_AES_256_GCM_SHA384`
  - `TLS_CHACHA20_POLY1305_SHA256` (fast on mobile CPUs without AES hardware acceleration)

### 7.2 How TLS 1.3 Achieves a 1-RTT Handshake
In TLS 1.2, the client waited 1 RTT just to find out which key-exchange group the server wanted. In TLS 1.3, the client **guesses the most common group (`X25519`) upfront** and attaches its key share directly inside `ClientHello`:

1. **Flight 1 (Client → Server):**
   - `ClientHello` + `supported_versions (1.3)` + **`key_share`** ($A = g^x \bmod n$) + AEAD cipher suites.
   *(Note: If the server doesn't support the guessed group, it sends a `HelloRetryRequest` asking for a different curve — adding 1 extra RTT only in rare fallback cases.)*
2. **Flight 2 (Server → Client):**
   - `ServerHello` + server **`key_share`** ($B = g^y \bmod n$).
   - Both sides now immediately have $g^{xy} \bmod n$!
   - **Handshake Encryption Begins:** Server immediately encrypts `EncryptedExtensions`, **`Certificate`** *(hiding website identity metadata from passive sniffers!)*, **`CertificateVerify`** *(signature proving ownership of the private key)*, and **`Finished`** using `server_handshake_traffic_secret`.
3. **Flight 3 (Client → Server):**
   - Client verifies the certificate and signature, derives the application keys, sends **`Finished`**, and **immediately sends encrypted `GET /`** in the exact same flight!

### 7.3 Key Derivation (`HKDF`) & Traffic Encryption
TLS 1.3 passes the Diffie-Hellman shared secret (plus optional PSK) through **HKDF (`HKDF-Extract` + `HKDF-Expand` using `SHA-256`/`SHA-384`)** to cleanly separate keys by stage and direction:
- `client_handshake_traffic_secret` & `server_handshake_traffic_secret` → encrypt the handshake messages (`Certificate`, `Finished`)
- `client_application_traffic_secret` & `server_application_traffic_secret` → generate the AEAD `(key, iv)` used to encrypt/decrypt all HTTP records (`GET /`, HTML/JSON bodies)
- `resumption_master_secret` → generates session tickets (`PSK`) for future reconnects

### 7.4 `0-RTT` (Zero Round-Trip Time) Early Data & Certificate Compression
- **`0-RTT` via PSK:** If the client previously connected and stored a server-issued **Pre-Shared Key (PSK / session ticket)**, the client can send **encrypted `GET /` application data right inside the first `ClientHello` flight**!
  - **Trade-off / Caution:** `0-RTT` early data is **not replay-protected** (an attacker could replay the first packet). Backends must restrict `0-RTT` exclusively to safe, **idempotent** operations (`GET` / idempotent reads), never non-idempotent mutations (`POST /transfer`). A server can refuse an early request with HTTP **`425 Too Early`** ([RFC 8470](https://www.rfc-editor.org/rfc/rfc8470)) so the client retries after the handshake.
- **Certificate Compression (RFC 8879):** Server certificate chains can span multiple KB across multiple TCP segments, eating into TCP's initial congestion window. Compressing certificates (`zlib` / `brotli` / `zstd`) keeps TLS 1.3's Flight 2 compact so it finishes inside fewer TCP segments.

---

## 8. Version Comparison, Interview Q&A & Glossary

### Quick Comparison: TLS `1.1` vs. `1.2` vs. `1.3`

- **TLS 1.1 (Deprecated — 2006):**
  - Handshake latency: **2-RTT**
  - Key exchange: Static RSA / DH / ECDHE (RSA had no Forward Secrecy)
  - Bulk encryption: `CBC` mode with explicit IVs, `3DES`, `RC4` — **no AEAD**
  - Integrity/Hash: `SHA-1` / `MD5` MAC-then-Encrypt (vulnerable to padding/timing attacks)
  - Handshake privacy: Certificates sent in plaintext
- **TLS 1.2 (Legacy/Compatibility — 2008):**
  - Handshake latency: **2-RTT** (1-RTT with session resumption)
  - Key exchange: Supports both weak **Static RSA** (no PFS) and modern **`ECDHE`** (PFS)
  - Bulk encryption: Introduced **AEAD** (`AES-GCM`, `ChaCha20-Poly1305`), though legacy `CBC` suites still exist in weak configs
  - Handshake privacy: Certificates still sent in plaintext
- **TLS 1.3 (Current Standard — 2018):**
  - Handshake latency: **1-RTT** (or **0-RTT** with PSK)
  - Key exchange: **Ephemeral Diffie-Hellman (`ECDHE` / `X25519` / `FFDHE`)** — Perfect Forward Secrecy in all full handshakes (not in PSK-only resumption or `0-RTT` data)
  - Bulk encryption: **AEAD only** (`AES-128-GCM`, `AES-256-GCM`, `ChaCha20-Poly1305`)
  - Key derivation: Clean **`HKDF`** schedule separating handshake vs. application keys
  - Handshake privacy: Server `Certificate` and extensions are **encrypted**

### High-Frequency Interview Questions

- **Why does TLS use Asymmetric encryption for the handshake and Symmetric encryption for the data?**
  Asymmetric crypto (RSA/ECDSA/DH) solves authentication and safely sharing a secret over an untrusted wire, but is orders of magnitude slower due to modular exponentiation / curve math. Once both sides derive the same secret, Symmetric AEAD (`AES-GCM` / `ChaCha20-Poly1305`) encrypts bulk HTTP data using fast bitwise/block operations.
- **What is Perfect Forward Secrecy (PFS), and why did static RSA fail it?**
  PFS guarantees that compromising a server's long-term Private Key in the future cannot decrypt recorded traffic from the past. Static RSA failed PFS because clients encrypted every session's Pre-Master Secret with that same server Public Key — leaking the Private Key (e.g., Heartbleed) unlocked all past captured sessions. **`ECDHE`** fixes this by using fresh ephemeral secrets ($x$, $y$) discarded after every session.
- **How does TLS 1.3 cut handshake time from 2-RTT to 1-RTT?**
  The client predicts the key-exchange algorithm (`X25519`) and sends its public key share ($g^x \bmod n$) immediately inside **`ClientHello`**, instead of spending 1 RTT just negotiating algorithms first.
- **How is actual HTTP data encrypted and authenticated in modern TLS?**
  Using an **AEAD** cipher (`AES-GCM` or `ChaCha20-Poly1305`): each record is encrypted with a directional symmetric traffic key and a unique sequence-based **nonce/IV**, producing **ciphertext + an authentication tag** that stops bit-flipping/tampering.
- **Why is `0-RTT` dangerous for `POST` or payment endpoints?**
  Because `0-RTT` early data sent in the very first `ClientHello` lacks single-use server randomness, an attacker can replay that initial packet to the server multiple times — so `0-RTT` must only be allowed for strictly idempotent requests.
- **What is SNI (`Server Name Indication`), and why do reverse proxies/CDNs need it?**
  SNI places the target domain name inside `ClientHello` so a single server IP hosting multiple HTTPS domains knows which domain's TLS certificate to present before any encrypted HTTP `Host` header arrives.

### Glossary

- **AEAD (Authenticated Encryption with Associated Data):** Encryption mode (`AES-GCM`, `ChaCha20-Poly1305`) providing confidentiality, integrity, and authenticity in one pass.
- **PKI (Public Key Infrastructure):** Hierarchy of Root CAs, Intermediate CAs, and Leaf X.509 Certificates used to verify server identity.
- **Perfect Forward Secrecy (PFS):** Property ensuring past session traffic stays unreadable even if the server's long-term private key is later compromised.
- **Diffie-Hellman (`DH` / `ECDHE`):** Key-agreement algorithm letting two parties compute a shared secret ($g^{xy} \bmod n$ or ECC equivalent) over an untrusted network.
- **HKDF:** HMAC-based Key Derivation Function used in TLS 1.3 to expand shared secrets into separate handshake and directional application keys.
- **SNI (Server Name Indication):** `ClientHello` extension specifying the requested hostname before HTTP begins.
- **PSK (Pre-Shared Key) / `0-RTT`:** Resumption ticket from a prior session enabling immediate encrypted application data on the first flight.
- **Heartbleed:** Critical 2014 OpenSSL buffer over-read vulnerability allowing attackers to read server memory and steal private keys.

---

## 9. References

- [RFC 8446 — The Transport Layer Security (TLS) Protocol Version 1.3](https://www.rfc-editor.org/rfc/rfc8446)
- [RFC 5246 — The Transport Layer Security (TLS) Protocol Version 1.2](https://www.rfc-editor.org/rfc/rfc5246)
- [RFC 8996 — Deprecating TLS 1.0 and TLS 1.1](https://www.rfc-editor.org/rfc/rfc8996)
- [The Illustrated TLS 1.3 Connection](https://tls13.xargs.org/)
