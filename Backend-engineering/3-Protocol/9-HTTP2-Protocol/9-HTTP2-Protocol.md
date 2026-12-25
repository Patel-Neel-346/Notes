---
title: HTTP/2 — Multiplexed Streams, Server Push vs. Early Hints, CPU Trade-offs & HOL Blocking
tags:
  - backend-engineering
  - networking
  - http2
  - multiplexing
  - head-of-line-blocking
  - hpack
  - alpn
  - early-hints
type: technical-note
status: active
source: Hussein Nasser — Backend Engineering Course · HTTP/2 Deep Dive
related:
  - "[[Backend-engineering/3-Protocol/8-HTTP-Protocol/8-HTTP-Protocol|8. HTTP/1.1 Protocol]]"
  - "[[Backend-engineering/3-Protocol/10-HTTP3-Protocol/10-HTTP3-Protocol|10. HTTP/3 & QUIC]]"
  - "[[Backend-engineering/3-Protocol/5-TCP-Protocol/5-TCP-Protocol|5. TCP Protocol]]"
  - "[[Backend-engineering/3-Protocol/6-TLS-Protocol/6-TLS-Protocol|6. TLS Protocol]]"
  - "[[Backend-engineering/2-Communication-patterns/6-HTTP3-and-QUIC/1.HTTP3-and-QUIC|HTTP/3 & QUIC]]"
  - "[[Backend-engineering/2-Communication-patterns/7-Communication-patterns/6.Multiplexing-Demultiplexing|Multiplexing & Demultiplexing]]"
---

# ⚡ HTTP/2 — Multiplexing, Stream IDs, Trade-offs & Performance

**HTTP/2** (evolved from Google's **SPDY** protocol, RFC 7540 / RFC 9113) redesigned how HTTP uses TCP: instead of opening up to **6 parallel TCP connections per domain** just to download page assets without stalling, HTTP/2 multiplexes many concurrent request/response **streams** over **one single TCP connection**.

### Quick Mental Model

- **HTTP/1.1 problem:** Because HTTP pipelining failed, each TCP connection handles only 1 active request-response at a time (marked busy until the response finishes). Browsers work around this by opening up to **6 TCP connections per domain**.
- **HTTP/2 solution:** Splits binary traffic into tagged **Streams** (`Stream 1`, `Stream 3`, `Stream 5`, `Stream 7`) interleaved on a **single TCP connection** — so hundreds of assets load concurrently.
- **Hidden cost:** HTTP/2 is **not universally faster** for every backend workload! It raises backend **CPU usage** (binary frame parsing + per-stream flow control) and still suffers from **TCP Head-of-Line Blocking** underneath.

### Topics Covered

- **§1.** Socket-Level Refresh — Why HTTP/1.1 Bottlenecks at 6 Connections (`00:00–03:25`)
- **§2.** How HTTP/2 Works — Binary Streams & Odd/Even Stream IDs (`03:25–04:30`)
- **§3.** HTTP/2 Server Push (Deprecated) vs. `103 Early Hints` (`04:30–07:30`)
- **§4.** Pros of HTTP/2 (`HPACK`, `ALPN`, Connection Efficiency) (`07:30–09:00`)
- **§5.** Cons & Hidden Costs — TCP HOL Blocking & Backend CPU Spikes (`08:50–15:25`)
- **§6.** Benchmark & Workload Rule of Thumb — HTTP/1.1 vs. HTTP/2 (`15:25–17:05`)
- **§7.** Interview Q&A & Glossary

---

## 1. Socket-Level Refresh — Why HTTP/1.1 Hits a Wall

Zooming down to the raw TCP socket layer shows why HTTP/1.1 struggled as web pages grew asset-heavy:

1. Client opens a TCP connection and sends `GET /index.html`. While waiting, that TCP pipe is **busy** — no other request can safely share it because HTTP/1.1 pipelining failed.
2. Once `index.html` returns, the browser discovers JS, CSS, and dozens of images.
3. Sending them one-by-one sequentially on 1 socket would be painfully slow, so browsers (such as Chrome) open up to **6 parallel TCP connections per domain**.
4. **Why 6 connections still hurt:** Paying 6× TCP 3-way handshakes, 6× TLS handshakes, and 6× TCP slow-start ramps wastes bandwidth/RTTs — and any page with 50+ resources still queues behind those 6 slots.

---

## 2. How HTTP/2 Works — Binary Streams & Multiplexing

![HTTP/2 Multiplexing and Server Push](images/http2-multiplexing-and-push.png)
*Figure 1: Top — HTTP/2 multiplexes concurrent client requests (`stream 1, 3, 5, 7`) over one TCP pipe. Bottom — legacy Server Push (`stream 2, 4, 6`).*

Instead of plain text lines on separate sockets, HTTP/2 introduces **binary framing** with a **Stream ID** attached to every frame:

- **One TCP Connection, Many Concurrent Streams:** The client fires `GET /main.js` (`stream 1`), `GET /main.css` (`stream 3`), `GET /img1.jpg` (`stream 5`), and `GET /img2.jpg` (`stream 7`) **simultaneously** down the same pipe.
- **Odd vs. Even Stream IDs:**
  - **Odd IDs (`1, 3, 5, 7, ...`):** Streams initiated by the **client**.
  - **Even IDs (`2, 4, 6, ...`):** Streams initiated by the **server** (historically used by Server Push).
  - **ID `0`:** Reserved for messages about the whole connection. Stream IDs only increase and are never reused on the same connection.
- **Out-of-Order Completion at Layer 7:** A concurrent server can process all incoming streams concurrently and reply to `Stream 7` before `Stream 3` finishes — because each frame carries its exact Stream ID, the browser reassembles every asset cleanly without mixing them up. *(Note: Layer 4 TCP underneath still imposes byte ordering, covered in §5.)*

### The Frames Inside a Connection
Every frame starts with a **9-byte header** (length, type, flags, Stream ID). The main frame types are:

| Frame | Purpose |
| :--- | :--- |
| `HEADERS` | Request or response headers (compressed with HPACK) |
| `DATA` | Body bytes |
| `SETTINGS` | Connection configuration, such as `SETTINGS_MAX_CONCURRENT_STREAMS` |
| `WINDOW_UPDATE` | Flow control (per stream and per connection) |
| `RST_STREAM` | Cancel one stream without closing the connection |
| `PING` | Liveness check and RTT measurement |
| `GOAWAY` | Graceful shutdown of the connection |

Method, path and status travel as **pseudo-headers** (`:method`, `:path`, `:scheme`, `:authority`, `:status`); `:authority` takes the place of `Host`.

---

## 3. Server Push (Dead) vs. `103 Early Hints` (Modern)

### How HTTP/2 Server Push Worked
When the client requested `GET /index.html` (`stream 1`), the server tried to be clever and preemptively push `main.css` (`stream 2`), `main.js` (`stream 4`), and `img.jpg` (`stream 6`) before the browser even parsed HTML to ask for them.

### Why Server Push Failed and Was Removed
(Chrome disabled it in version 106 in 2022, and Firefox removed it in 2024. The mechanism still exists in the HTTP/2 spec.)

1. **Blind waste on cached assets:** The server had no reliable way to know whether the client **already cached** `main.css` or `main.js` — pushing them anyway wasted bandwidth and server CPU.
2. **Configuration nightmare:** Deciding *which* assets to push per route quickly grew brittle and unmaintainable.
3. **Broke the web's Request-Response contract:** Existing HTTP client libraries and APIs expect 1 request → 1 response, not sudden unsolicited multi-stream pushes — making general client support complex and fragile.

### The Replacement: `103 Early Hints`
Instead of pushing full file bytes, the server immediately sends a lightweight **`103 Early Hints`** interim header (while still computing the main HTML response) listing future resources (`Link: </main.css>; rel=preload`) — letting the **browser** check its local cache and fetch only what it actually needs.

---

## 4. Pros of HTTP/2

- **Multiplexing Over One Connection:** Replaces up to 6 browser TCP connections with 1 warm TCP/TLS connection, eliminating extra handshake latency and sharing congestion windows.
- **Safe Header Compression (`HPACK`):** HTTP/1.1 has no header compression. SPDY compressed headers with zlib, and the **CRIME** attack leaked cookies through the compressed size (servers and CDNs such as Cloudflare had to turn that compression off). HTTP/2 introduced **`HPACK`** (static table, dynamic table and Huffman coding) to compress repetitive headers in a way that resists this. Bodies are still compressed separately with `gzip`/`br`.
- **Secure by Default (`TLS` + `ALPN`):** Due to **protocol ossification**, 1990s middleboxes and routers on port `80` expected plain ASCII HTTP/1.1 and dropped unfamiliar binary HTTP/2 frames. Using **TLS** (which browsers require for HTTP/2, although the spec also allows cleartext `h2c`) prevented middlebox interference and forced encryption by default, while the TLS **`ALPN`** extension negotiates `h2` vs. `http/1.1` right inside the TLS handshake.

---

## 5. Cons & Hidden Costs of HTTP/2

### 5.1 TCP Head-of-Line (HOL) Blocking
While HTTP/2 fixes Layer 7 pipelining stalls, **every stream still shares one Layer 4 TCP byte stream**:

![HTTP/2 TCP Head-of-Line Blocking](images/http2-tcp-hol-blocking.png)
*Figure 2: Dropping a single TCP packet (`3`, belonging to `stream 2`) stalls `stream 2`, `stream 3`, and `stream 4` even though packets `4–8` arrived cleanly.*

```text
Client sends 10 independent HTTP/2 streams on 1 TCP connection:
  Stream 1 packet DROPS  ──X
  Streams 2..10 arrive intact at server kernel!
  Result: TCP holds Streams 2..10 trapped in the kernel buffer!
          Backend application sees NOTHING until Stream 1's packet retransmits.
```

Because TCP only sees an ordered sequence of opaque bytes (it knows nothing about HTTP/2 Stream IDs), **one single dropped packet in Stream 1 stalls all 9 other completely unrelated streams** (everything sent after the lost bytes) until TCP retransmits it. *(This exact limitation motivated **HTTP/3 over QUIC/UDP**, which pushes stream awareness down to Layer 4.)*

### 5.2 Server Push Failure
Server Push never gained reliable adoption and is deprecated/removed across major browsers (Chrome, etc.).

### 5.3 Higher Backend CPU & Memory Usage
Nothing in networking is free — HTTP/2 shifts extra transport-like parsing work into your backend HTTP server:
- **HTTP/1.1 Server Loop:** Read socket bytes until header terminator + `Content-Length` → hand request directly to application handler → done. Minimal parsing overhead.
- **HTTP/2 Server Loop:** Continuously parse binary frames, demultiplex interleaved **Stream IDs** (`1`, `3`, `4`...), maintain per-stream state tables, enforce **per-stream flow control**, and buffer partial frames across concurrent streams.
- **Real production effect:** Turning on HTTP/2 under high request throughput causes **server CPU usage to jump noticeably** compared to HTTP/1.1 (which may require scaling out containers/pods if CPU-bound).

---

## 6. Performance Benchmark & When to Stick with HTTP/1.1

### 100-Tile Image Test (Throttled 3G Network)
Loading a single photo sliced into **100 independent image tiles** over a throttled 3G connection cleanly reveals the difference:
- **HTTP/1.1:** Restricted to **6 concurrent connections** — tiles load in staggered batches of 6 and take substantially longer.
- **HTTP/2:** Sends all **100 image requests concurrently** over 1 multiplexed connection (governed by configurable `SETTINGS_MAX_CONCURRENT_STREAMS`), finishing dramatically faster.

### Engineering Rule of Thumb: Don't Upgrade Blindly
HTTP/2 is **not** automatically faster for every workload:
- **Use HTTP/2 when:** Clients issue **many concurrent requests over one connection** — browser page loads with dozens of JS/CSS/image assets, high-concurrency gRPC streams, or high-RTT mobile networks.
- **HTTP/1.1 can still win when:** An internal backend receives **low concurrency per connection** or **one fast 1-ms request at a time** (where there is nothing to multiplex!). In that scenario, HTTP/2's binary frame parsing and per-stream flow-control overhead just burn extra CPU for zero concurrency gain.

---

## 7. Interview Q&A & Glossary

### High-Frequency Interview Questions

- **How does HTTP/2 fix HTTP/1.1's 6-connection browser bottleneck?**
  By multiplexing multiple independent requests and responses over **one TCP connection** using binary frames tagged with unique **Stream IDs** (odd IDs for client-initiated streams, even IDs for server-initiated streams).
- **What is TCP Head-of-Line Blocking in HTTP/2?**
  Even though HTTP/2 streams are logically independent at Layer 7, they share a single Layer 4 TCP connection. If one TCP segment belonging to Stream 1 is lost, the kernel stalls delivery of **all other streams (2..N)** until the lost packet is retransmitted.
- **Why was HTTP/2 Server Push deprecated, and what replaced it?**
  Servers couldn't tell if clients already cached pushed assets (wasting bandwidth), configuration became complex, and unsolicited responses broke standard request-response assumptions. **`103 Early Hints`** replaced it by letting the server hint resource URLs while the client decides what to fetch from cache vs. network.
- **Why did HTTP/2 adopt `HPACK`, and why do browsers require TLS (`ALPN`) for it?**
  **`HPACK`** enabled safe header compression without falling to the **CRIME** cookie-extraction attack that broke SPDY's zlib header compression. **TLS** bypassed **protocol ossification** (legacy port `80` middleboxes dropping binary HTTP/2), while **`ALPN`** negotiated `h2` during the TLS handshake.
- **When might HTTP/1.1 outperform or be preferred over HTTP/2 on a backend?**
  When connections handle single sequential requests (low concurrency, ultra-fast responses) where multiplexing offers no benefit — avoiding HTTP/2's higher **CPU overhead** from binary frame parsing and per-stream flow control.

### Glossary

- **Stream ID:** Integer identifier inside HTTP/2 binary frames separating concurrent requests/responses (`odd` = client, `even` = server).
- **Multiplexing:** Interleaving multiple independent logical streams simultaneously over a single physical/TCP connection.
- **Server Push:** Deprecated HTTP/2 feature where servers proactively pushed unrequested assets (`even` streams) to clients.
- **`103 Early Hints`:** Informational HTTP status code hinting preloadable subresources so browsers check cache and fetch proactively.
- **`HPACK`:** HTTP/2 header compression algorithm designed to prevent CRIME-style side-channel leaks.
- **TCP Head-of-Line Blocking:** Delay where one lost TCP segment blocks delivery of all other multiplexed HTTP/2 streams sharing that socket.
- **`SETTINGS_MAX_CONCURRENT_STREAMS`:** Configurable HTTP/2 cap limiting how many parallel streams a peer may open simultaneously.

---

## 8. References

- [RFC 9113 — HTTP/2](https://www.rfc-editor.org/rfc/rfc9113)
- [RFC 8297 — An HTTP Status Code for Indicating Hints (`103 Early Hints`)](https://www.rfc-editor.org/rfc/rfc8297)
- [RFC 7541 — HPACK: Header Compression for HTTP/2](https://www.rfc-editor.org/rfc/rfc7541)
