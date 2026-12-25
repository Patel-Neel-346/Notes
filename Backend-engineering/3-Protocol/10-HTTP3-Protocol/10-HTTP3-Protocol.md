---
title: HTTP/3 & QUIC — Solving TCP HOL Blocking, Connection Migration, QPACK & Trade-offs
tags:
  - backend-engineering
  - networking
  - http3
  - quic
  - udp
  - head-of-line-blocking
  - qpack
  - connection-migration
  - pmtud
type: technical-note
status: active
source: Hussein Nasser — Backend Engineering Course · HTTP/3 & QUIC Deep Dive
related:
  - "[[Backend-engineering/3-Protocol/9-HTTP2-Protocol/9-HTTP2-Protocol|9. HTTP/2 Protocol]]"
  - "[[Backend-engineering/3-Protocol/11-gRPC-Protocol/11-gRPC-Protocol|11. gRPC Protocol]]"
  - "[[Backend-engineering/3-Protocol/4-UDP-Protocol/4-UDP-Protocol|4. UDP Protocol]]"
  - "[[Backend-engineering/3-Protocol/6-TLS-Protocol/6-TLS-Protocol|6. TLS Protocol]]"
  - "[[Backend-engineering/3-Protocol/3-IP-Protocol/3-IP-Protocol|3. IP Protocol]]"
  - "[[Backend-engineering/2-Communication-patterns/6-HTTP3-and-QUIC/1.HTTP3-and-QUIC|HTTP/3 & QUIC (Patterns)]]"
---

# 🚀 HTTP/3 & QUIC — Transport-Level Streams Over UDP

**HTTP/3** (RFC 9114) keeps HTTP/2's best idea — multiplexed streams over a single connection — and **replaces TCP entirely with QUIC** (RFC 9000), a modern encrypted transport protocol built on top of **UDP**.

### Quick Mental Model

- **Why replace TCP?** HTTP/2 proved that multiplexing concurrent streams on one connection works brilliantly — *except* TCP treats everything as one strictly ordered byte stream (**TCP Head-of-Line Blocking**), and TCP's connection-level flow/congestion control collides with HTTP/2's stream-level flow control.
- **QUIC's breakthrough:** Push stream awareness, reliability, congestion control, and **TLS 1.3** down into a new Layer 4 transport over raw **UDP** — so losing a packet in `Stream 2` no longer blocks `Stream 1`, `Stream 3`, or `Stream 4`. (Ordering and flow control are per stream; congestion control applies to the whole connection.)
- **Bonus wins + real costs:** 1-RTT merged connection + TLS setup, seamless **Connection Migration** across Wi-Fi ↔ 4G/5G via `Connection ID`, and `QPACK` header compression — traded against higher **CPU usage**, **UDP firewall blocks**, and strict **no-fragmentation (`DF=1`)** MTU sizing.

### Topics Covered

- **§1.** Why HTTP/3 Left TCP Behind (`00:00–05:15`)
- **§2.** Walkthrough — How HTTP/3 Eliminates TCP HOL Blocking (`05:15–14:50`)
- **§3.** Key Features of QUIC — Merged TLS 1.3 Handshake & Connection Migration (`14:50–19:50`)
- **§4.** Why HTTP/3 Needed `QPACK` Instead of `HPACK` (And CRIME Recap) (`19:50–24:20`)
- **§5.** Cons & Operational Limits — CPU, UDP Blocks & IP Fragmentation (`24:20–27:30`)
- **§6.** HTTP Evolution Summary (`1.1` vs. `2` vs. `3`), Interview Q&A & Glossary

---

## 1. Why HTTP/3 Left TCP Behind

HTTP/2 had two fundamental friction points caused by running atop TCP:

1. **TCP Head-of-Line (HOL) Blocking:** TCP segments carry sequential byte offsets and **must be delivered strictly in order** to the application. Even though Request 10 has nothing to do with Request 1, losing a single packet from Request 1 traps Requests 2–10 inside the kernel buffer until retransmission finishes. *(Note: this mostly impacts lossy public/mobile networks; inside low-loss datacenters packet drops are far rarer.)*
2. **Flow Control & Congestion Control Fighting Across Layers:** HTTP/2 runs stream-level flow control at Layer 7 while TCP runs separate connection-wide flow/congestion control in the OS kernel — causing the two layers to conflict under load.

**QUIC's design:** Drop TCP, build on **UDP** (which imposes zero ordering, handshake, or retransmission constraints), and implement **per-stream ordering and flow control, loss recovery, congestion control, and TLS 1.3** directly inside QUIC.

---

## 2. Walkthrough — Eliminating TCP Head-of-Line Blocking

![HTTP/3 Independent Streams Over QUIC](images/http3-quic-streams.png)
*Figure 1: When packet `3` (belonging to `stream 2`) drops over QUIC, only `stream 2` waits for retransmission — `stream 1`, `stream 3`, and `stream 4` are delivered immediately to the server app.*

Consider a browser sending 4 concurrent ~3,000-byte requests over a 1,500-byte MTU link (`8` packets total: `1,2` = `main.js`, `3,4` = `main.css`, `5,6` = `img1.jpg`, `7,8` = `img2.jpg`):

- **Over HTTP/2 (TCP):**
  - Packets `1–8` are sequential TCP segments.
  - If **packet `3` drops**, `1,2` (`stream 1`) is delivered, **but packets `4, 5, 6, 7, 8` stay stuck in the kernel TCP receive buffer**. The backend app doesn't even know `GET /img1.jpg` (`stream 3`) or `GET /img2.jpg` (`stream 4`) arrived!
- **Over HTTP/3 (QUIC / UDP):**
  - Packets `1–8` travel as UDP datagrams carrying QUIC `STREAM` frames with both **Stream IDs** and per-stream offsets.
  - When **datagram `3` (`stream 2`) drops**:
    - `1, 2` (`stream 1`) → delivered immediately ✅
    - `5, 6` (`stream 3`) → delivered immediately ✅
    - `7, 8` (`stream 4`) → delivered immediately ✅
    - **Only `stream 2`** waits ⏳ until datagram `3` is retransmitted!
  - In effect, QUIC gives **each stream its own independent ordered reliability**, rather than locking all streams to one global TCP queue.

*(The stream numbers `1–4` here are just labels. In real HTTP/3, client request streams have IDs `0, 4, 8, 12, ...`.)*

---

## 3. QUIC Superpowers — Merged TLS 1.3 & Connection Migration

### 3.1 Single 1-RTT Handshake (Transport + TLS 1.3 Merged)
TCP was designed before encryption was standard on the internet, so HTTPS historically paid two sequential handshakes: TCP 3-way handshake + TLS 1.3 handshake.

Because QUIC controls the whole stack over UDP, it **embeds TLS 1.3 directly inside the QUIC connection setup** — completing transport setup + key exchange in **1 RTT** (or **0-RTT** on resumed sessions; as in TLS 1.3, `0-RTT` data can be replayed, so use it only for idempotent requests).

The browser cannot know in advance that a server speaks HTTP/3, so it usually connects over TCP first and learns it from an `Alt-Svc: h3=":443"` response header (or looks it up in a DNS `HTTPS` record).

### 3.2 Per-Stream Flow Control, Connection-Wide Congestion Control
QUIC tracks a flow-control window per stream (plus one for the whole connection), preventing one misbehaving or high-volume stream from using up all the receive buffer and starving the others. **Congestion control** is not per stream: it works on the connection's network path, much like TCP's, so packet loss can still slow the overall sending rate.

### 3.3 Connection Migration (Wi-Fi ↔ 4G/5G Without Dropping)
Because UDP has no notion of a connection, QUIC identifies connections with its own **`Connection ID`** instead of the IP and port:

- **With TCP:** Moving out of Wi-Fi range onto 4G/5G changes your device's **Source IP** (and usually the **Source Port**). Because TCP keys sessions by the 4-tuple `(Src IP, Src Port, Dst IP, Dst Port)`, active connections immediately break and must reconnect.
- **With QUIC:** Your device sends packets from the **new IP and port** carrying a **`Connection ID` that the server issued earlier** for this connection. The server recognizes it, checks the new path (`PATH_CHALLENGE` / `PATH_RESPONSE`), migrates the session to the new IP/port, and continues without dropping the download or call! (On a deliberate switch of network, the client uses a fresh spare ID, so observers cannot link the old and new paths.)

> [!warning] Connection ID Hijacking Risk
> The QUIC `Connection ID` must sit in **plaintext** in the outer packet header so a server managing thousands of connections knows *which* TLS decryption key to look up before decrypting the payload. Seeing a `Connection ID` is not enough to read or forge data (packets are still protected by the TLS keys). But because UDP source IPs can be spoofed, an attacker could copy or redirect packets so that the server sends traffic to the wrong address, so servers must validate a new address (path validation) and limit how much they send to it until then.

---

## 4. Why HTTP/3 Uses `QPACK` Instead of `HPACK` (CRIME Recap)

You can't simply run HTTP/2 unchanged over QUIC — **header compression** breaks without TCP ordering:

1. **Why naive header compression is dangerous (`CRIME` attack):** HTTP/1.1 itself never compressed headers; CRIME hit TLS compression and SPDY's header compression. DEFLATE replaces repeated substrings with back-references, even across headers. An attacker injecting guesses (`Cookie: secret=a...`) from a webpage while sniffing encrypted packet sizes watches the packet shrink whenever a guess matches the victim's secret cookie/JWT!
2. **HTTP/2's fix (`HPACK`):** Replaced raw stream DEFLATE with a dynamic/static lookup table mapping repeated headers to short index numbers (instead of sending the whole `Cookie: ...` header again). However, **`HPACK` relies strictly on TCP's in-order delivery** — if Stream 1 inserts an entry into the header table and Stream 10 references it, Stream 1 *must* arrive first.
3. **HTTP/3's fix (`QPACK`):** Because QUIC delivers streams **out of order** (Stream 10 can arrive while Stream 1 is waiting on a dropped packet), `HPACK` would desynchronize and fail. HTTP/3 uses **`QPACK`**, redesigned with separate encoder/decoder control streams, so the encoder can choose how much risk of blocking to accept (from none, by referencing only acknowledged entries, to a limited number of blocked streams in exchange for better compression).

---

## 5. Cons & Operational Trade-offs of HTTP/3 & QUIC

- **Even Higher CPU Usage:** Moving TLS 1.3 + QUIC reliability + per-stream sequence tracking + per-stream flow windows + congestion control + `Connection ID` parsing + `QPACK` into userspace increases server CPU work compared to kernel-offloaded TCP + HTTP/1.1 (or even HTTP/2). Optimizing QUIC CPU efficiency remains an active focus for proxies and CDNs.
- **Corporate Firewalls Blocking UDP:** Many enterprise networks and strict proxies drop all outbound UDP traffic (aside from DNS port `53`), forcing browsers to automatically fall back to HTTP/2 over TLS/TCP.
- **Zero Tolerance for IP Fragmentation (`DF = 1` + PMTUD):**
  - Sending oversized UDP/QUIC datagrams that routers split into IP fragments causes severe reliability and spoofing vulnerabilities.
  - QUIC sets the **`DF` (Don't Fragment)** flag and relies on **Path MTU Discovery (PMTUD)**: if a router has a smaller MTU, it drops the packet and returns **ICMP Fragmentation Needed** (IPv4) or **Packet Too Big** (IPv6), prompting QUIC to resize its datagrams downward so every packet fits cleanly into a single unfragmented IP packet.
  - Because ICMP is often blocked, QUIC can also probe the path itself (**DPLPMTUD**, [RFC 8899](https://www.rfc-editor.org/rfc/rfc8899)) by sending padded packets and seeing which sizes are acknowledged. A path must support UDP payloads of at least `1200` bytes for QUIC to work.

---

## 6. HTTP Evolution Summary, Interview Q&A & Glossary

### Evolution at a Glance (`HTTP/1.1` vs. `HTTP/2` vs. `HTTP/3`)

- **HTTP/1.1:**
  - Transport: **TCP** (text protocol; `keep-alive`, `chunked` encoding)
  - Concurrency: Up to **6 parallel TCP connections** per domain (pipelining disabled)
  - Encryption: Optional TLS (`http://` or `https://`)
  - HOL Blocking: Application-level & TCP-level
- **HTTP/2:**
  - Transport: **TCP** (binary framing; `HPACK` header compression)
  - Concurrency: Multiplexed streams over **1 TCP connection** (odd = client, even = server)
  - Encryption: Effectively **TLS required** in browsers (`ALPN` negotiation)
  - HOL Blocking: Layer 7 fixed, **Layer 4 TCP HOL blocking remains**
- **HTTP/3:**
  - Transport: **QUIC over UDP** (binary framing; **`QPACK`** header compression)
  - Concurrency: Independent per-stream reliability & flow control over **1 QUIC connection**
  - Encryption: **Mandatory TLS 1.3 built directly into QUIC** (`1-RTT` / `0-RTT`)
  - HOL Blocking: **Eliminated across streams**; adds **Connection Migration** across IP changes

### High-Frequency Interview Questions

- **How does HTTP/3 solve HTTP/2's TCP Head-of-Line Blocking?**
  By replacing TCP with **QUIC over UDP**, attaching Stream IDs and sequence numbers directly inside QUIC packets at Layer 4. Dropping a datagram belonging to Stream 2 only stalls Stream 2 — independent Streams 1, 3, and 4 are delivered immediately to the application.
- **How does QUIC keep connections alive when a phone switches from Wi-Fi to 5G?**
  QUIC packets carry a **`Connection ID`**. Even though the client's IP address and source port change on network handoff (breaking a TCP 4-tuple), the server matches the `Connection ID` (one it issued for this connection), validates the new path, and seamlessly migrates the session.
- **Why couldn't HTTP/3 reuse HTTP/2's `HPACK` compression?**
  `HPACK` assumes every frame arrives in strict TCP order so dynamic dictionary updates stay synchronized. Because QUIC delivers streams out of order, HTTP/3 introduced **`QPACK`**, which lets the encoder avoid or limit HOL blocking while still compressing headers.
- **Why is HTTP/3's handshake faster than HTTP/2's?**
  HTTP/2 pays a TCP 3-way handshake plus a TLS handshake separately; QUIC merges transport setup and **TLS 1.3** into a single **1-RTT** handshake (and supports **`0-RTT`** resumption).
- **What happens if a QUIC packet is too big for a router along the path?**
  QUIC disables IP fragmentation (`DF = 1`) and uses **PMTUD** — catching **ICMP Fragmentation Needed / Packet Too Big** messages, or probing with padded packets (DPLPMTUD), and keeping its datagrams within the path's smallest MTU.

### Glossary

- **QUIC:** UDP-based, multiplexed, encrypted Layer 4 transport protocol powering HTTP/3 (RFC 9000).
- **Connection ID:** Unencrypted QUIC header identifier allowing sessions to survive client IP/port changes (**Connection Migration**).
- **`QPACK`:** Header compression algorithm resistant to head-of-line blocking, designed for out-of-order HTTP/3 streams.
- **CRIME Attack:** Side-channel attack exploiting DEFLATE compression ratios (in TLS and SPDY) to infer secret cookies/tokens from encrypted packet sizes.
- **Path MTU Discovery (PMTUD):** Technique using `DF = 1` + ICMP feedback to find the smallest MTU along a route without IP fragmentation.

---

## 7. References

- [RFC 9000 — QUIC: A UDP-Based Multiplexed and Secure Transport](https://www.rfc-editor.org/rfc/rfc9000)
- [RFC 9114 — HTTP/3](https://www.rfc-editor.org/rfc/rfc9114)
- [RFC 9204 — QPACK: Field Compression for HTTP/3](https://www.rfc-editor.org/rfc/rfc9204)
