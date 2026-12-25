---
title: TCP (Transmission Control Protocol) — Connections, Segments, Handshakes & Socket Lab
tags:
  - backend-engineering
  - networking
  - tcp
  - layer-4
  - transport-layer
  - sockets
  - handshake
  - time-wait
  - mss
  - backlog
type: technical-note
status: active
source: Hussein Nasser — Backend Engineering Course · Transmission Control Protocol (TCP)
related:
  - "[[Backend-engineering/3-Protocol/3-IP-Protocol/3-IP-Protocol|3. IP Protocol]]"
  - "[[Backend-engineering/3-Protocol/4-UDP-Protocol/4-UDP-Protocol|4. UDP Protocol]]"
  - "[[Backend-engineering/3-Protocol/6-TLS-Protocol/6-TLS-Protocol|6. TLS Protocol]]"
  - "[[Backend-engineering/3-Protocol/2-OSI-Model/1-OSI-Model|2. OSI Model]]"
  - "[[Backend-engineering/2-Communication-patterns/6-HTTP3-and-QUIC/1.HTTP3-and-QUIC|HTTP/3 & QUIC]]"
  - "[[Backend-engineering/2-Communication-patterns/7-Communication-patterns/6.Multiplexing-Demultiplexing|Multiplexing & Demultiplexing]]"
  - "[[Backend-engineering/2-Communication-patterns/7-Communication-patterns/7.Stateless-vs-Stateful|Stateless vs. Stateful]]"
---

# 🔗 Transmission Control Protocol (TCP) — Reliable, Stateful Transport

TCP is a **Layer 4 (Transport Layer)** protocol (`Protocol = 6` in IPv4) that turns IP's unreliable packet delivery into a **reliable, ordered, bidirectional byte stream**. While UDP simply fires datagrams and forgets them, TCP actively *controls transmission* — managing connections, acknowledgments, retransmissions, flow control, and congestion control inside the OS kernel.

### Quick Mental Model

- **Stream of bytes, not discrete messages:** Your app writes bytes (such as an HTTP request via `axios` or `fetch`), and the OS kernel slices and wraps them into TCP segments that fit inside IP packets.
- **Stateful & connection-oriented:** Client and server must perform a **3-way handshake** before sending application data, and both store session state (file descriptors, buffers, sequence numbers) in RAM.
- **Guaranteed delivery & ordering:** Missing segments are retransmitted; out-of-order segments are reassembled before your app reads them.
- **Header cost:** **20 bytes** minimum (up to **60 bytes** with options) — meaning a combined IPv4 + TCP header starts at **40 bytes** and can reach **120 bytes** worst case.

### Topics Covered

- **§1.** What "Transmission Control" Means & Byte Streams (`00:00–05:45`)
- **§2.** Use Cases & Bidirectional Communication (`05:45–08:25`)
- **§3.** Connections, 4-Tuple Hashing, Out-of-Order Recovery & Retransmission (`08:25–15:55`)
- **§4.** Connection Establishment — The 3-Way Handshake (`15:55–21:30`)
- **§5.** Sending Data, Pipelining & Cumulative Acknowledgments (`21:30–26:45`)
- **§6.** Closing a Connection — 4-Way Handshake & `TIME_WAIT` (`26:45–30:10`)
- **§7.** Anatomy of a TCP Segment, Flags & MSS Calculation (`31:15–40:10`)
- **§8.** Hands-On Lab — Building a TCP Server in Node.js & C (`40:10–55:10`)
- **§9.** Interview Q&A & Glossary

---

## 1. What "Transmission Control" Means & Byte Streams

UDP handles *transmission*, but TCP adds **control**:

- **Layer 4 Ports:** Like UDP, TCP uses 16-bit ports (`0–65,535`) so multiple applications on the same IP host can communicate concurrently (**multiplexing and demultiplexing**).
- **Controlled Byte Stream:** Applications do not send self-contained "TCP messages." You write a stream of bytes into a socket, and the OS kernel buffers and chunks them into **TCP segments** (each encapsulated inside a Layer 3 IP packet).
- **Connection & State Required:** You cannot fire data to a random TCP port without opening a session first. Because UDP lacks this control and acts like an unthrottled firehose, firewalls often block or rate-limit UDP more aggressively than TCP.
- **Header Footprint:** Default TCP header is **20 bytes** (expandable to **60 bytes** with options), stacked atop IPv4's **20–60 bytes**. Sending a tiny keystroke (a 1-byte `\n`, or the 2 bytes `ls`) over SSH or `netcat` carries at least **40 bytes** of IP + TCP headers alongside it.

---

## 2. Real-World Use Cases & Bidirectional Nature

Whenever corrupted, missing, or reordered bytes would break correctness, TCP is the default transport:

- **Text & Chat Messaging:** Unlike video frames, you cannot visually guess or interpolate missing characters in text.
- **Remote Shells (`SSH`, port `22`) & Database Connections (`PostgreSQL`, `MySQL`):** A dropped or garbled SQL query could corrupt data or execute the wrong operation.
- **Web Communication (`HTTP/1.1` & `HTTP/2`):** Built directly over TCP. *(Note: `HTTP/3` moves to **QUIC** over UDP so it can implement independent streams/channels without TCP's connection-wide head-of-line blocking.)*

### TCP Is Bidirectional (Full-Duplex), Not Request-Response
Even though HTTP imposes a synchronous request-response pattern on top of TCP, **TCP itself is fully bidirectional**: after the handshake, Client A can send segments to Server B at the exact same time Server B pushes segments to Client A (the foundation used by **WebSockets**).

---

## 3. Connections, 4-Tuple Hashing & Retransmission

### 3.1 The 4-Tuple & Socket File Descriptor (Layer 5 Session)
A TCP connection is a formal agreement stored as session state on **both** machines:

- Every inbound TCP segment is identified by its **4-tuple**: `(Source IP, Source Port, Destination IP, Destination Port)`.
- The OS hashes these four values to perform an $O(1)$ lookup in its connection table and locate the matching **Socket / File Descriptor (FD)** (a Layer 5 Session concept).
- **Drop if unknown:** If an incoming segment does not match an established connection in the table, the OS rejects it, normally by replying with `RST` (a `SYN` to a listening port is the exception, since it starts a new connection). You cannot inject blind data packets without first completing a handshake.

### 3.2 How Many Connections Can One Server Handle?
If ports only go up to `65,535`, why can platforms like WhatsApp handle **~3 million concurrent TCP connections per server**?

- Because the `65,535` limit only applies when `(Source IP, Destination IP, Destination Port)` are all fixed.
- Across the internet, clients arrive from millions of different **Source IPs** and **Source Ports**, so the 4-tuple space is practically unbounded.
- **Real server limits:** **RAM** (each open socket FD + send/receive buffers consumes kernel memory) and **CPU** (hashing the 4-tuple on packet arrival and maintaining/resizing connection hash tables under heavy connection churn).

### 3.3 Out-of-Order Arrival, Multipath TCP & Retransmission
Because underlying IP packets have no fixed path across internet routers, `Segment 1`, `Segment 2`, and `Segment 3` can arrive out of order — or get dropped completely.

- TCP numbers every **byte** of the stream; each segment carries the **Sequence Number** of its first byte so the receiver can buffer and reassemble segments in exact order before delivering bytes to the application.
- If `Segment 1` is missing while `2` and `3` arrive, TCP holds `2` and `3` and triggers **retransmission** of `1` — this is what makes TCP reliable.
- *(Related extension: **Multipath TCP (MPTCP)** lets a device like a smartphone split one logical connection across multiple interfaces simultaneously, such as Wi-Fi + LTE, and reassemble segments at the receiver.)*

---

## 4. Connection Establishment — The 3-Way Handshake

Before any application data moves, both endpoints must synchronize their initial **Sequence Numbers** (one for each direction of the bidirectional connection) via a **3-way handshake**:

![TCP 3-Way Handshake](images/tcp-3way-handshake.svg)
*Figure 1: TCP 3-way handshake (`SYN` → `SYN-ACK` → `ACK`) synchronizing both directions' sequence numbers.*

Walking through Client `10.0.0.1:5555` connecting to an SSH server at `10.0.0.2:22`:

1. **`SYN` (Client → Server):** Client sets the `SYN` flag and sends its initial sequence number (e.g., `Seq = 1000`).
2. **`SYN-ACK` (Server → Client):** Server acknowledges the client's `SYN` (`Ack = 1001`) and sends its own initial sequence number (e.g., `Seq = 5000`) for server-to-client traffic.
3. **`ACK` (Client → Server):** Client acknowledges the server's `SYN` (`Ack = 5001`). The connection keyed by `(10.0.0.1, 5555, 10.0.0.2, 22)` is now **`ESTABLISHED`** on both sides and ready to exchange data. (The client created its socket before sending the `SYN`; the server application gets a **Socket File Descriptor** for this connection when it calls `accept()`.)

Real initial sequence numbers are randomized (to make blind spoofing harder); `1000` and `5000` are just easy examples. A `SYN` uses up one sequence number, which is why the `ACK` is `+1`.

> [!note] Latency cost of reliability
> Every brand-new TCP connection pays at least **1 full Round-Trip Time (RTT)** for the 3-way handshake before sending a single byte of application payload (and TLS adds even more round trips unless cached/resumed).

---

## 5. Sending Data, Pipelining & Cumulative ACKs

Once the handshake succeeds, sending a command (e.g., `ls` over SSH) works as follows:
1. Client wraps the bytes in a TCP segment and sends it over IP.
2. Server OS hashes the 4-tuple, confirms an open FD exists, delivers the bytes to the process on port `22`, and sends back an **`ACK`**.

### Pipelining (Don't Wait 1 RTT Per Segment)
Sending one segment and blocking until its `ACK` returns would waste huge amounts of time on round-trip latency. TCP **pipelines** multiple in-flight segments (`Seq 1`, `Seq 2`, `Seq 3`) simultaneously — bounded by **Flow Control** (how much buffer space the receiving server has) and **Congestion Control** (how much traffic intermediate routers can carry).

### Cumulative Acknowledgments & Lost Segment Recovery

- **Cumulative ACK:** Sending `ACK 3` tells the sender *"I received segment 3 and everything before it (1 and 2)"* — allowing multiple segments to be acknowledged in a single `ACK`.
- **Packet Loss Recovery:** Suppose Client sends `Seq 1`, `Seq 2`, `Seq 3`, and `Seq 3` gets dropped along the route:
  - Server receives `1` and `2`, so it replies with **`ACK 2`**.
  - Client sees `2` acknowledged while `3` remains unacknowledged (or times out), and **retransmits `Seq 3`**.
  - Once `Seq 3` arrives, Server replies with **`ACK 3`**.

> [!note] The numbering above is simplified
> Real TCP numbers **bytes**, not segments, and the ACK number is the **next byte expected**. If bytes `1–100` arrived, the reply is `ACK 101`.

**How the sender detects loss:**
- **Retransmission Timeout (RTO):** No ACK arrives in time, so the segment is sent again.
- **Fast Retransmit:** Three duplicate ACKs (for example, later segments keep arriving but one in the middle is missing) trigger a resend without waiting for the timer.
- **SACK (Selective Acknowledgment):** An option that lets the receiver say which later blocks it already has, so only the missing ones are resent.

**Congestion Control in short:** the sender keeps a **congestion window (`CWND`)**. It starts small and grows quickly (**slow start**), then grows gradually (**congestion avoidance**), and shrinks when loss or ECN signals congestion. The amount of unacknowledged data in flight is limited to the smaller of `CWND` and the receiver's advertised window.

---

## 6. Closing a Connection — 4-Way Handshake & `TIME_WAIT`

Because TCP is bidirectional, **each direction closes independently** using a **4-way handshake** (`FIN` / `ACK` pairs):

![TCP 4-Way Connection Termination](images/tcp-4way-close.svg)
*Figure 2: Graceful TCP teardown (`FIN` → `ACK`, `FIN` → `ACK`) including the `TIME_WAIT` state.*

1. **Client sends `FIN`:** Signals it has finished sending data. Server checks its 4-tuple table first so random peers cannot close someone else's socket.
2. **Server sends `ACK`:** Confirms receipt of the client's `FIN`.
3. **Server sends `FIN`:** Once the server finishes its own pending writes, it sends its own `FIN`.
4. **Client sends `ACK`:** The server's side of the connection is now fully `CLOSED`, so its kernel can free the connection state right away (the socket FD itself is released when the application calls `close()`).

### Why `TIME_WAIT` Matters
Notice in Figure 2 that the **initiator** (the side that sent the first `FIN`) does **not** destroy its socket immediately after sending the final `ACK` — it enters **`TIME_WAIT`** (typically lasting `2 × MSL`, often up to ~4 minutes depending on OS tuning; Linux uses a fixed 60 seconds).

- **Purpose:** Prevents delayed/retransmitted segments still floating on the network from the old connection from accidentally arriving after a new connection reuses the exact same 4-tuple and corrupting the new session. It also lets the initiator re-send the final `ACK` if that `ACK` was lost and the peer sends its `FIN` again.
- **Backend symptom:** Running `netstat` / `ss` on a proxy or client that opens and closes thousands of short-lived connections reveals thousands of sockets sitting in `TIME_WAIT` — which is why connection pooling (`keep-alive`) is critical.
- **Spoofed `FIN`/`RST` risk:** If an attacker discovers an active 4-tuple (and sequence window) and can spoof the Source IP, they can attempt to inject forged `FIN` or `RST` packets to tear down connections.

---

## 7. Anatomy of a TCP Segment, Flags & MSS

A TCP segment sits directly inside the payload of an IP packet (`Protocol = 6`):

![TCP Header Layout](images/tcp-header.svg)
*Figure 3: Standard 20-byte TCP header (5 rows × 4 bytes) plus optional extensions up to 60 bytes.*

### Header Fields (20 Bytes Default)

- **Source Port & Destination Port (`16 bits` each):** `0–65,535` — identifies sending and receiving processes.
- **Sequence Number (`32 bits`):** Tracks byte/segment position in the stream ($2^{32} \approx 4.29\text{ billion}$ values before wrapping around to `0` — conceptually the same 32-bit wraparound challenge PostgreSQL faces with transaction IDs).
- **Acknowledgment Number (`32 bits`):** Next sequence number expected from the peer. It has its own dedicated field (separate from Sequence Number) so an endpoint can **piggyback** an ACK while simultaneously transmitting its own outbound data.
- **Data Offset / Header Length (`4 bits`):** Specifies where the TCP header ends (5 words = 20 bytes default, up to 15 words = 60 bytes with options).
- **Control Flags (`8 bits` in [RFC 9293](https://www.rfc-editor.org/rfc/rfc9293); older descriptions count 9 by including `NS`):**
  - `SYN` — synchronize sequence numbers (start connection)
  - `ACK` — acknowledgment number is valid
  - `FIN` — sender finished sending data (graceful close)
  - `RST` — abort/reset connection immediately (unexpected packet or error)
  - `PSH` — push buffered data immediately to application
  - `URG` — marks Urgent Pointer field as active (rarely used today)
  - `ECE` (ECN-Echo) — receiver echoes router congestion warning back to sender
  - `CWR` (Congestion Window Reduced) — sender confirms it shrank its congestion window after `ECE`
  - `NS` — ECN-nonce concealment protection (experimental, now historic)
- **Window Size (`16 bits`):** Advertises how many bytes the receiver's buffer can currently accept (**Flow Control**). Base maximum is $2^{16} - 1 = 65,535$ bytes (~64 KB), expandable up to ~1 GB via the TCP **Window Scale** option (agreed during the handshake).
- **Checksum (`16 bits`) & Urgent Pointer (`16 bits`) + Options:** Integrity verification across header + payload + IP pseudo-header, plus optional extensions (MSS, Window Scale, SACK, Timestamps).

### Maximum Segment Size (MSS) & MTU Math
How much application payload fits cleanly into a single TCP segment without causing Layer 3 IP fragmentation?

```text
Standard Ethernet MTU      :  1,500 bytes
- IPv4 Header (default)    :    -20 bytes
- TCP Header (default)     :    -20 bytes
──────────────────────────────────────────
Standard MSS Payload       :  1,460 bytes
```

- Each side announces its MSS in the handshake. If none is announced, the default is `536` bytes for IPv4 (`1,220` for IPv6); on standard `1500`-MTU networks it is normally `1,460` bytes (IPv4).
- TCP options use part of that space: with **Timestamps** enabled (common on Linux), each segment carries `1,448` bytes of data.
- In cloud datacenters supporting **Jumbo Frames** (e.g., `9,000`-byte MTU), MSS can scale much higher to reduce per-packet header and interrupt overhead.

---

## 8. Hands-On Lab — Building a TCP Server (Node.js & C)

### 8.1 High-Level: Node.js (`node:net`)

Node's built-in `net` module wraps socket creation, `listen()`, `accept()`, and the OS event loop so your callback runs **only after the 3-way handshake succeeds**:

```javascript
import net from "node:net";

const server = net.createServer((socket) => {
  // Fires ONLY after SYN -> SYN-ACK -> ACK succeeds
  console.log(
    `TCP handshake successful with ${socket.remoteAddress}:${socket.remotePort}`
  );

  socket.write("Hello client!\n");

  socket.on("data", (data) => {
    console.log(`Received data: ${data.toString()}`);
  });
});

// Explicitly bind to loopback (avoid binding to all interfaces unintentionally)
server.listen(8800, "127.0.0.1", () => {
  console.log("TCP server listening on 127.0.0.1:8800");
});
```

- **Small writes & Nagle's Algorithm:** Multiple small `socket.write()` calls may be coalesced by the kernel (Nagle's Algorithm) until prior data is acknowledged or a full MSS segment fills, unless `socket.setNoDelay(true)` is enabled.
- **Running it:** save as `server.mjs` (so `import` works) and run `node server.mjs`.
- **Built-in multi-client isolation:** Opening two terminal sessions creates two distinct JavaScript closures and two separate kernel sockets (e.g., client ports `64409` and `64428`) staying alive concurrently.

### 8.2 Low-Level: C (`SOCK_STREAM`, `listen`, `backlog`, `accept`)

Writing TCP in C exposes the crucial **`listen()` + `accept()` + `backlog`** pipeline that high-level runtimes hide:

```c
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>

int main(void) {
    int port = 8801;
    int sockfd, newsock;
    struct sockaddr_in serverAddr, newAddr;
    socklen_t addr_size;
    char buffer[1024];

    // 1. Create TCP socket (SOCK_STREAM instead of UDP's SOCK_DGRAM)
    sockfd = socket(AF_INET, SOCK_STREAM, 0);

    memset(&serverAddr, 0, sizeof(serverAddr));
    serverAddr.sin_family = AF_INET;
    serverAddr.sin_port = htons(port);
    serverAddr.sin_addr.s_addr = inet_addr("127.0.0.1");

    // 2. Bind socket FD to 127.0.0.1:8801
    bind(sockfd, (struct sockaddr *)&serverAddr, sizeof(serverAddr));

    // 3. Listen with backlog queue size = 5 (kernel handles 3-way handshake here)
    listen(sockfd, 5);
    printf("[+] Listening on 127.0.0.1:%d\n", port);

    // 4. Accept one completed connection from the queue -> returns a NEW client socket FD
    addr_size = sizeof(newAddr);
    newsock = accept(sockfd, (struct sockaddr *)&newAddr, &addr_size);

    strcpy(buffer, "Hello\n");
    send(newsock, buffer, strlen(buffer), 0);

    close(newsock);
    close(sockfd);
    return 0;
}
```

### Why `listen()` Backlog & `accept()` Speed Matter in Backends / Proxies
- **`listen(sockfd, backlog)`:** The OS kernel itself completes incoming 3-way handshakes and places ready connections in an **accept queue** of size `backlog` (`5` in the example).
- **Full accept queue:** If your application takes too long to call `accept()`, the queue fills up and new clients fail to complete handshakes or time out.
- **Kernel limits:** On Linux the requested `backlog` is silently capped by `net.core.somaxconn`. Half-open handshakes (only `SYN` received) are tracked separately in the **SYN queue**.
- **One client only:** The C example calls `accept()` once, sends `Hello`, and exits. A real server calls `accept()` in a loop.
- **`accept()` returns a NEW socket FD:** Unlike UDP (where one socket reads everyone's datagrams), TCP's `accept()` pops one client connection off the queue and gives you a dedicated `newsock` FD for that client.
- **How proxies scale `accept()`:** High-concurrency proxies and servers often dedicate a main thread (or event loop) solely to calling `accept()` as fast as possible and dispatching each returned `newsock` FD to worker threads/pools.

### 8.3 Testing with `netcat` (Default Mode Is TCP)

```bash
# Test Node.js TCP server (omit -u since TCP is netcat's default)
nc 127.0.0.1 8800

# Open a second terminal simultaneously to verify concurrent sockets
nc 127.0.0.1 8800

# Compile & test the C TCP server
gcc main.c -o tcp_server
./tcp_server
nc 127.0.0.1 8801
```

---

## 9. Interview Q&A & Glossary

### High-Frequency Interview Questions

- **How can a single server handle 3 million TCP connections if TCP ports only go up to `65,535`?**
  Connections are keyed by the **4-tuple** `(Src IP, Src Port, Dst IP, Dst Port)`. Clients come from thousands/millions of distinct Source IPs and Source Ports, so incoming connections to `ServerIP:443` are only bounded by RAM (socket buffers/FDs) and CPU — not the 16-bit port count.
- **Why does TCP need separate Sequence Number and Acknowledgment Number fields?**
  Because TCP is **bidirectional (full-duplex)** — a single segment can transmit outbound data (using its `Sequence Number`) while simultaneously acknowledging inbound data from the peer (using its `Acknowledgment Number`).
- **What is the difference between Flow Control and Congestion Control?**
  **Flow Control** prevents overwhelming the **receiving server's buffer** (via TCP `Window Size`). **Congestion Control** prevents overwhelming **intermediate network routers** (via `CWND`, packet loss detection, and `ECN`/`ECE`/`CWR`).
- **What happens if a backend calls `accept()` too slowly under heavy traffic?**
  Completed 3-way handshakes pile up in the kernel's `listen()` **accept queue** (`backlog`). Once full, new incoming clients cannot connect or receive `SYN-ACK` reliably.
- **Why does a closed TCP connection linger in `TIME_WAIT`?**
  The initiator waits (`2 × MSL`) so late/retransmitted packets from the closed session expire on the network and cannot corrupt a new connection reusing the same 4-tuple.
- **How is standard MSS (`1,460` bytes) calculated?**
  Standard Ethernet MTU (`1,500` bytes) minus default IPv4 header (`20` bytes) minus default TCP header (`20` bytes) = `1,460` bytes.

### Glossary

- **`SOCK_STREAM`:** Socket type representing a reliable, connection-oriented TCP byte stream.
- **3-Way Handshake (`SYN` / `SYN-ACK` / `ACK`):** Connection setup that exchanges initial sequence numbers for both directions.
- **4-Way Teardown (`FIN` / `ACK`):** Independent graceful closure of each half of a bidirectional TCP connection.
- **`TIME_WAIT`:** Post-close waiting state on the initiator side to catch lingering in-flight packets before freeing the 4-tuple.
- **Cumulative `ACK`:** A single `ACK N` confirming receipt of all data before byte `N` (in the simplified segment numbering of §5, segment `N` and everything before it).
- **MSS (Maximum Segment Size):** Largest TCP payload (`1,460B` standard) that fits inside one unfragmented IP packet on a standard `1,500B` MTU link.
- **Window Size:** 16-bit header field (scalable via TCP Options) advertising receiver buffer availability for flow control.
- **Accept Queue (`backlog`):** Kernel queue holding handshaked TCP connections waiting for the application to call `accept()`.
- **Nagle's Algorithm:** Kernel optimization that buffers small outbound writes until a full MSS segment or prior ACK arrives (trades latency for bandwidth efficiency).

---

## 10. References

- [RFC 9293 — Transmission Control Protocol (TCP)](https://www.rfc-editor.org/rfc/rfc9293)
- [Node.js Documentation — Net (`node:net`)](https://nodejs.org/api/net.html)
- [Cloudflare — What is TCP?](https://www.cloudflare.com/learning/ddos/glossary/tcp-ip/)
