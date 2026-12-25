---
title: HTTP/1.1 — Request/Response Anatomy, Keep-Alive, Smuggling, Pipelining & HTTP/2–3 Preview
tags:
  - backend-engineering
  - networking
  - http
  - http1-1
  - keep-alive
  - http-smuggling
  - pipelining
  - http2
  - http3
  - alpn
type: technical-note
status: active
source: Hussein Nasser — Backend Engineering Course · HTTP/1.1 Deep Dive
related:
  - "[[Backend-engineering/3-Protocol/5-TCP-Protocol/5-TCP-Protocol|5. TCP Protocol]]"
  - "[[Backend-engineering/3-Protocol/6-TLS-Protocol/6-TLS-Protocol|6. TLS Protocol]]"
  - "[[Backend-engineering/3-Protocol/7-WebSockets-Protocol/7-WebSockets-Protocol|7. WebSockets Protocol]]"
  - "[[Backend-engineering/3-Protocol/9-HTTP2-Protocol/9-HTTP2-Protocol|9. HTTP/2 Protocol]]"
  - "[[Backend-engineering/2-Communication-patterns/6-HTTP3-and-QUIC/1.HTTP3-and-QUIC|HTTP/3 & QUIC]]"
  - "[[Backend-engineering/2-Communication-patterns/7-Communication-patterns/6.Multiplexing-Demultiplexing|Multiplexing & Demultiplexing]]"
---

# 🌐 HTTP/1.1 — Anatomy, Persistent Connections, Pipelining & Evolution

**HTTP/1.1** is the text-based **Layer 7 (Application Layer)** protocol that has powered the web for decades — and is still widely used in modern backends alongside HTTP/2 and HTTP/3 because of its simplicity, debuggability, and predictable connection semantics.

### Quick Mental Model

- **HTTP runs on top of TCP (and optionally TLS for HTTPS):** Every HTTP/1.1 request and response is a formatted ASCII start line and headers (plus an optional body, which can be any bytes) carried inside a TCP byte stream.
- **Why HTTP/1.1 replaced HTTP/1.0:** Added **persistent connections (`keep-alive`)**, mandatory **`Host` headers** (enabling multi-tenant virtual hosting on 1 IP), and **`Transfer-Encoding: chunked`** for streaming responses without knowing total size upfront.
- **Why HTTP/1.1 hits a concurrency ceiling:** One TCP connection can cleanly process only **one request-response at a time** (HTTP pipelining failed in practice due to response-ordering Head-of-Line blocking) — which is why browsers open multiple TCP connections per domain or upgrade to HTTP/2 and HTTP/3.

### Topics Covered

- **§1.** Client-Server Architecture & HTTP Request Anatomy (`00:00–07:20`)
- **§2.** The `Host` Header & Multi-Homed Virtual Hosting (`05:25–07:00`)
- **§3.** HTTP Response Anatomy & Why HTTP/2 Dropped Status Text (`07:20–10:55`)
- **§4.** HTTP/1.0 Limitations vs. HTTP/1.1 (`keep-alive` & `chunked`) (`12:55–18:10`)
- **§5.** HTTP Request Smuggling & HTTP Pipelining (`18:10–25:30`)
- **§6.** Brief Preview — HTTP/2 (SPDY, `ALPN`, Ossification) & HTTP/3 (QUIC) (`25:30–31:15`)
- **§7.** Interview Q&A & Glossary

---

## 1. Client-Server Architecture & HTTP Request Anatomy

![HTTP Request Anatomy](images/http-request-anatomy.png)
*Figure 1: The five structural pieces of an HTTP/1.1 request (`Method`, `Path`, `Protocol`, `Headers`, `Body`) alongside a `curl -v` trace.*

An **HTTP Client** (browser, `curl`, Python, Node.js/`axios`) sends requests to an **HTTP Server** (Nginx, Apache, IIS, Apache Tomcat, Lighttpd, Node.js, Python Tornado). Every HTTP request consists of **five parts**:

1. **Method:** `GET` (read), `POST` (create/submit), `PUT` (update/replace — often replaced by `POST` in web forms), `DELETE`, `HEAD` (headers only), `PATCH` (partial update), `OPTIONS` (ask what is allowed, e.g., CORS preflight). `GET`, `HEAD` and `OPTIONS` are **safe** (read-only); `PUT` and `DELETE` are **idempotent** (repeating them has the same effect), `POST` is not.
2. **Path:** Everything after the domain's first `/` — e.g., `/about` in `http://husseinnasser.com/about`, or `/` if none is given.
   - **Query Parameters & URL Limits:** `GET` requests carry parameters in the URL's query string (`?page=2&sort=asc`) and normally have no body. Most servers cap URL length (commonly **2,000–8,000 characters**), so large payloads belong in a `POST` **Body** rather than the URL.
3. **Protocol:** `HTTP/1.0`, `HTTP/1.1`, `HTTP/2`, or `HTTP/3`.
4. **Headers:** Key-value metadata pairs (`Host`, `User-Agent`, `Accept`, `Content-Type`, `Content-Length`, `Cookie`, `Authorization`).
5. **Body:** Optional payload (typically empty for `GET`, populated for `POST`/`PUT` and bounded by `Content-Length` or `Transfer-Encoding: chunked`).

Example raw wire request from `curl -v http://husseinnasser.com/about`:

```http
GET /about HTTP/1.1
Host: husseinnasser.com
User-Agent: curl/7.79.1
Accept: */*
```

---

## 2. Why `Host` Is Mandatory — Multi-Homed Hosting

HTTP/1.0 did not define the `Host` header (it was optional at best) because **one IP address hosted one website** — connecting to that IP was unambiguous.

Today, platforms like **Netlify**, **Cloudflare**, or a single **Nginx** server host **hundreds or thousands of domains on the exact same IP address**:
- At Layer 3/4 (IP & TCP), `site1.com`, `site2.com`, and `site3.com` all hit the **identical destination IP**.
- The **HTTP/1.1 `Host` header** tells the backend server *which virtual host/website folder* to serve for that request.

---

## 3. HTTP Response Anatomy & the DevTools `HTTP/2` Quirks

![HTTP Response Anatomy](images/http-response-anatomy.jpg)
*Figure 2: The five pieces of an HTTP response (`Protocol`, `Code`, `Code Text`, `Headers`, `Body`) — note how HTTP/2 omits the human-readable reason text (`301` vs. `301 Moved Permanently`).*

1. **Protocol:** e.g., `HTTP/1.1` or `HTTP/2`
2. **Status Code:** e.g., `200`, `301` (redirect via `location` header), `304` (Not Modified), `404` (Not Found), `500` (Server Error)
3. **Code Text (Reason Phrase):** e.g., `OK` in `HTTP/1.1 200 OK`
4. **Headers:** `location`, `date`, `content-type`, `server` (`ghs`), `content-length`, security headers (`x-frame-options`, `x-xss-protection`)
5. **Body:** Response payload (HTML, JSON, image bytes), delimited by `content-length` or chunked framing.

> [!note] HTTP/1.1 `200 OK` vs. HTTP/2 `301`
> Running `curl -v http://nginx.org` returns `HTTP/1.1 200 OK` with human-readable reason text. Starting in **HTTP/2**, the spec removed reason text (`HTTP/2 301`) to stop wasting wire bytes on redundant text — which actually caused Chrome DevTools to show blank tooltips when hovering over status codes unless the browser supplies its own lookup table.

---

## 4. HTTP/1.0 vs. HTTP/1.1 — Persistent Connections & Streaming

### Why HTTP/1.0 Was Slow & Limiting
- **New TCP connection per request:** Open TCP → `GET /index.html` → close TCP; open TCP → `GET /image1.png` → close TCP; open TCP → `GET /style.css` → close TCP. In the 1990s this saved scarce server RAM (no idle socket file descriptors), but today paying TCP's 3-way handshake + slow-start cost for every tiny asset destroys latency and thrashes the server.
- **No Chunked Transfer Encoding:** If the length was not known upfront, an HTTP/1.0 server had to leave out `Content-Length` and mark the end of the body by **closing the connection**. So the connection could not be reused, and the client could not tell a complete response from a truncated one.
- **Optional `Host` header:** Multi-tenant virtual hosting on shared IPs was unreliable.

### What HTTP/1.1 Fixed
- **Persistent Connections (on by default; `Connection: close` turns them off):** Opens one TCP connection and reuses it sequentially across `index.html`, images, CSS, and JS — eliminating repeated handshake latency and cutting server CPU overhead.
- **`Transfer-Encoding: chunked`:** Lets servers stream body chunks incrementally without knowing total `Content-Length` ahead of time (enabling **Server-Sent Events** and progressive streaming).
- **Mandatory `Host` Header:** Standardized multi-homed hosting.

A chunked response on the wire looks like this (each chunk starts with its size in **hexadecimal**, and a `0` chunk ends the body):

```http
HTTP/1.1 200 OK
Transfer-Encoding: chunked

5
Hello
6
 World
0

```

---

## 5. HTTP Request Smuggling & HTTP Pipelining

### 5.1 HTTP Request Smuggling (Proxy vs. Backend Boundary Confusion)
Because HTTP/1.1 parses requests from a continuous TCP byte stream using text headers (`Content-Length` and `Transfer-Encoding`), **HTTP Request Smuggling** occurs when a front-end reverse proxy (e.g., Nginx) and a back-end server (e.g., Node.js) **disagree on where one request ends and the next begins**.

- **How attackers trigger it:** Sending ambiguous headers — such as **two conflicting `Content-Length` headers**, or **both `Content-Length` and `Transfer-Encoding: chunked`** in the same request.
- **Result:** The proxy reads length `A` and forwards the stream, while the backend reads length `B` and treats the leftover smuggled bytes as the **start of a hidden second request** (potentially bypassing proxy access rules to hit `/admin` directly).
- **Common variants:** `CL.TE` (proxy uses `Content-Length`, backend uses `Transfer-Encoding`) and `TE.CL` (the opposite).
- **Defences:** Reject ambiguous requests ([RFC 9112](https://www.rfc-editor.org/rfc/rfc9112) says `Transfer-Encoding` overrides `Content-Length`, and such a message ought to be treated as an error), keep proxy and backend software patched, and use HTTP/2 end-to-end where possible.

### 5.2 HTTP Pipelining (And Why Everyone Disabled It)
With `keep-alive`, sending Request 1 → waiting for Response 1 → sending Request 2 leaves the client idle for a full RTT per asset. **HTTP Pipelining** tried to borrow CPU pipelining (like washing Load 1 while drying Load 2):

```text
Client pipelines without waiting:  [GET /index.html]──[GET /img1.png]──[GET /img2.png]──► Server
Server MUST reply in strict FIFO:  [HTML (slow!) ... blocks img1 & img2! ...] ──► [img1] ──► [img2]
```

- **Why pipelining failed and is disabled by default in browsers:**
  1. **Head-of-Line (HOL) Blocking:** HTTP/1.1 has **no Request/Stream IDs** to match out-of-order responses back to requests. Even if `/img1.png` finishes in 1 ms, the server *must* wait until a slow `/index.html` finishes before sending `/img1.png` — otherwise the browser would render an image as HTML!
  2. **Broken Middle Proxies:** Proxies between client and server frequently corrupted or failed to preserve strict pipeline order.
  *(Contrast: DNS solves out-of-order multiplexing with a **Query ID**; HTTP/2 solves it with a **Stream ID**.)*

The workaround browsers use instead is to open several parallel TCP connections (typically up to **6 per origin**).

---

## 6. Preview: How HTTP/2 & HTTP/3 Solve HTTP/1.1's Limits

### 6.1 HTTP/2 (Evolved from Google's `SPDY`)
- **Multiplexing with Stream IDs:** Multiple requests and responses travel concurrently in binary frames over a **single TCP connection**, each tagged with a unique **Stream ID** — removing HTTP/1.1's application-layer HOL blocking.
- **Header Compression (`HPACK`):** HTTP/1.1 can compress bodies (`Content-Encoding: gzip`/`br`) but not headers. SPDY compressed headers with zlib, which was vulnerable to the **CRIME** attack (leaking session cookies via compressed sizes). HTTP/2 introduced `HPACK` to compress repetitive headers in a way that resists this.
- **Server Push (Deprecated):** Allowed servers to preemptively push assets, but was later removed from major browsers due to cache-wasting issues.
- **Why HTTP/2 Requires TLS in Browsers (`ALPN`) — Protocol Ossification:** (The spec also allows cleartext `h2c`, but browsers do not support it.) Decades-old middleboxes and routers on port `80` expected plain ASCII HTTP/1.1 (`GET / HTTP/1.1`) and **dropped unfamiliar binary HTTP/2 frames**. Wrapping HTTP/2 inside **TLS** hid the wire format from legacy middleboxes, and the TLS **`ALPN`** extension (replacing older `NPN`) lets client and server negotiate `h2` vs. `http/1.1` right during the TLS handshake.

### 6.2 HTTP/3 (HTTP over `QUIC` / UDP)
- **The Remaining Flaw in HTTP/2:** Even though HTTP/2 multiplexes streams at Layer 7, all streams still share **one Layer 4 TCP connection**. If a single TCP packet drops on the network, the OS kernel stalls **every** HTTP/2 stream waiting for that TCP retransmission (**TCP Head-of-Line Blocking**).
- **QUIC's Fix:** Moves reliability and congestion control into **QUIC on top of UDP**, making each stream independently recoverable — packet loss in Stream 1 no longer stalls Stream 2. QUIC has TLS 1.3 built in, uses ALPN `h3`, and browsers usually discover it through an `Alt-Svc: h3=":443"` response header (or a DNS `HTTPS` record).

---

## 7. Interview Q&A & Glossary

### High-Frequency Interview Questions

- **Why does HTTP/1.1 require the `Host` header when the IP header already has the Destination IP?**
  Multiple websites/domains frequently share one IP address behind load balancers or CDNs. Since TCP only routes to the IP, the server needs the `Host` header to identify which virtual host/site should handle the request.
- **What three major upgrades did HTTP/1.1 introduce over HTTP/1.0?**
  Persistent connections (`keep-alive` by default), `Transfer-Encoding: chunked` for unknown-length streaming, and mandatory `Host` headers for virtual hosting.
- **Why is HTTP/1.1 Pipelining disabled in modern browsers?**
  HTTP/1.1 lacks Request IDs to match responses out of order, causing **Head-of-Line Blocking** whenever a slow first response stalls tiny subsequent responses behind it — plus middle proxies broke FIFO ordering.
- **What causes HTTP Request Smuggling?**
  Ambiguous framing headers (like conflicting `Content-Length` values or combining `Content-Length` + `Transfer-Encoding`) cause a front-end proxy and back-end server to parse different request boundaries on the same persistent TCP stream.
- **Why did HTTP/2 effectively require HTTPS in browsers, and how is it negotiated?**
  **Protocol ossification** — legacy port `80` middleboxes rejected HTTP/2's binary framing. Encrypting inside TLS bypassed middlebox inspection, and **`ALPN`** inside `ClientHello` negotiates `h2` cleanly without extra round trips.
- **What problem in HTTP/2 motivated HTTP/3 (QUIC)?**
  **TCP Head-of-Line Blocking**: losing one TCP packet stalls *all* multiplexed HTTP/2 streams on that connection; HTTP/3 replaces TCP with **QUIC over UDP** so streams recover independently.

### Glossary

- **`keep-alive`:** HTTP/1.1 persistent TCP connection reuse across multiple sequential requests.
- **`Transfer-Encoding: chunked`:** Streaming framing mechanism allowing responses without a known upfront `Content-Length`.
- **HTTP Request Smuggling:** Exploit abusing proxy/backend disagreements over request boundaries on a shared TCP connection.
- **HTTP Pipelining:** Sending multiple HTTP/1.1 requests back-to-back on one connection without waiting for responses (disabled in practice due to HOL blocking).
- **Protocol Ossification:** Inability to evolve plaintext protocols on well-known ports because legacy middleboxes drop anything deviating from old wire syntax.
- **`ALPN` (Application-Layer Protocol Negotiation):** TLS extension allowing client and server to pick `h2` or `http/1.1` during the TLS handshake.
- **Head-of-Line (HOL) Blocking:** Condition where a stalled first packet/request holds up all independent requests or streams queued behind it.

---

## 8. References

- [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110)
- [RFC 9112 — HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112)
- [MDN Web Docs — Evolution of HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP/Basics_of_HTTP/Evolution_of_HTTP)
