---
title: Backend Networking — Reading and Writing Socket Data
tags:
  - backend-engineering
  - networking
  - linux-kernel
  - sockets
  - buffers
  - tcp
  - tls
  - http
  - nodejs
  - express
  - epoll
  - io_uring
  - zero-copy
type: technical-note
status: active
source:
  - "[[Backend Execution Patterns — Part 2|How Connections Reach a Backend (Part 2)]]"
related:
  - "[[Backend Execution Patterns — Part 1|Execution Patterns — Part 1]]"
  - "[[Backend Execution Patterns — Part 2|How Connections Reach a Backend (Part 2)]]"
  - "[[1.Async-Sync-Execution|Async & Sync Execution]]"
  - "[[5-TCP-Protocol|TCP Protocol]]"
  - "[[6-TLS-Protocol|TLS Protocol]]"
  - "[[1.Many-Ways-of-HTTPS|Many Ways of HTTPS]]"
---

# 📦 Backend Networking — How Data Is Read From and Written to a Socket

**Purpose:** Continue from [[Backend Execution Patterns — Part 2|Part 2 (How TCP Connections Reach a Backend)]]. This note follows the actual bytes: how Linux receives them, where socket buffers live, how a backend reads and writes, why data is copied between kernel space and user space, what `io_uring` changes, where TLS encryption/decryption happens, and how an HTTP library such as Node.js HTTP/Express turns bytes into a request object.

- **The central idea:** Establishing a TCP connection only creates a communication channel. The client and server still need to exchange bytes. Linux handles packet and TCP mechanics; the application runtime and protocol libraries turn those bytes into meaningful HTTP requests and responses.

---

## 📑 Contents

1. [[#1. Where this note continues from|Where this note continues from]]
2. [[#2. The four important socket structures|The four important socket structures]]
3. [[#3. What is a buffer?|What is a buffer?]]
4. [[#4. Receiving data: client to backend|Receiving data: client to backend]]
5. [[#5. TCP acknowledgements and receive-window flow control|TCP acknowledgements and receive-window flow control]]
6. [[#6. The `read()` system call and the kernel-to-user copy|The `read()` system call and the kernel-to-user copy]]
7. [[#7. Why copying costs performance|Why copying costs performance]]
8. [[#8. Readiness I/O: `select`, `poll`, and `epoll`|Readiness I/O: `select`, `poll`, and `epoll`]]
9. [[#9. `io_uring`: submitting reads and receiving completions|`io_uring`: submitting reads and receiving completions]]
10. [[#10. Zero-copy: what it means and what it does not mean|Zero-copy: what it means and what it does not mean]]
11. [[#11. TLS: where encryption and decryption happen|TLS: where encryption and decryption happen]]
12. [[#12. HTTP parsing and the job of Node.js and Express|HTTP parsing and the job of Node.js and Express]]
13. [[#13. Sending data: backend to client|Sending data: backend to client]]
14. [[#14. Send buffering, TCP segmentation, and Nagle's algorithm|Send buffering, TCP segmentation, and Nagle's algorithm]]
15. [[#15. Backpressure: what happens when one side is too slow?|Backpressure: what happens when one side is too slow?]]
16. [[#16. Complete example: one HTTPS API request and response|Complete example: one HTTPS API request and response]]
17. [[#17. Where the work happens: kernel, runtime, library, and application|Where the work happens: kernel, runtime, library, and application]]
18. [[#18. Important corrections and common misconceptions|Important corrections and common misconceptions]]
19. [[#19. Practical experiments and Linux commands|Practical experiments and Linux commands]]
20. [[#20. Glossary|Glossary]]
21. [[#21. Knowledge-check questions|Knowledge-check questions]]
22. [[#22. What happens to a process when `read()` blocks?|What happens to a process when `read()` blocks?]]
23. [[#23. I/O mechanisms across operating systems|I/O mechanisms across operating systems]]
24. [[#24. The lecture's Telnet `ls` example and Nagle's algorithm|The lecture's Telnet `ls` example and Nagle's algorithm]]
25. [[#25. The lecture's `curl` example and the latency trade-off|The lecture's `curl` example and the latency trade-off]]
26. [[#26. The October 2022 zero-copy proposal mentioned in the video|The October 2022 zero-copy proposal mentioned in the video]]
27. [[#27. Full lecture coverage checklist and transcript clarifications|Full lecture coverage checklist and transcript clarifications]]

---

## 1. Where this note continues from

[[Backend Execution Patterns — Part 2|Part 2]] covered the connection-establishment path:

```text
Client
  |
  | TCP SYN / SYN-ACK / ACK
  v
Server NIC
  |
  v
Linux networking stack
  |
  v
Listening socket
  |
  v
SYN/request state -> completed accept queue
  |
  v
accept() / asynchronous accept
  |
  v
New connected-socket file descriptor
```

At that point, the server has an established TCP connection and the backend has a file descriptor referring to its connected socket. **But no HTTP request has necessarily been read or processed yet.**

Now we follow the **data path**:

```text
Connection established
  |
  v
Client sends application bytes
  |
  v
Server NIC and Linux networking stack
  |
  v
TCP receive buffer for that connection
  |
  v
Backend reads bytes (read / recv / async I/O)
  |
  v
TLS decrypts bytes if this is HTTPS
  |
  v
HTTP parser interprets the HTTP message
  |
  v
Runtime creates request/response abstractions
  |
  v
Application route/controller executes
```

The response travels in the opposite direction, with HTTP serialization and TLS encryption before the resulting bytes are sent through the socket.

### The boundary to remember

- **Kernel:** Receives packets, validates and reassembles TCP stream data, manages socket buffers, acknowledgements, flow control, and socket transmission.
- **TLS implementation:** Performs the cryptographic record processing when TLS is implemented in the application/runtime's TLS stack (the common user-space arrangement).
- **HTTP implementation:** Parses HTTP bytes, identifies request lines/headers/body framing, and constructs request abstractions.
- **Application:** Runs route handlers, authentication/authorization, business logic, database operations, and builds the response.

*The exact boundaries can vary with TLS offload, kernel TLS (`kTLS`), proxies, runtimes, and libraries. The flow below describes the common Linux user-space TLS server path.*

---

## 2. The four important socket structures

The previous lecture discussed the two TCP listening queues:

- Incomplete connection/request state (often called the **SYN queue**).
- Completed connections waiting for the application to accept them (the **accept queue**).

For an established TCP connection, there are also **two important data-buffer concepts**:

- **Receive buffer:** Holds data received from the peer but not yet consumed by the application.
- **Send buffer:** Holds data queued by the local application for transmission and/or retained by TCP while it manages delivery and retransmission.

A simplified picture:

```text
LISTENING SOCKET
+---------------------------------------+
| Incoming   -->  SYN / request state   |
| connects   -->  Completed accept queue|
+---------------------------------------+
                    | accept()
                    v
CONNECTED SOCKET
                 +----------------+
Peer data    --> | Receive buffer | --> application reads
                 +----------------+
Application      +----------------+
writes       --> | Send buffer    | --> TCP sends to peer
                 +----------------+
```

> [!important] Queues vs Buffers
> The listening queues and the per-connection send/receive buffers are different things. The **accept queue** holds pending established *connections*, not HTTP request bodies. A **receive buffer** holds stream *data* for an established socket, not pending connections.

A real Linux TCP socket has more detailed internal structures and accounting (`sk_buff` lists, socket memory limits) than this simplified drawing. The terms "buffer" and "queue" are useful mental models, not a promise that the kernel stores everything in one simple contiguous array.

---

## 3. What is a buffer?

A **buffer** is a temporary memory area used to hold data while it moves between components or while a component waits to process or transmit it.

Think of a buffer like a waiting area:

1. Data arrives.
2. It is stored temporarily.
3. Another component consumes it when ready.
4. The storage becomes reusable as data is consumed or acknowledged, depending on which buffer is involved.

### 3.1 Why do we need buffers?

The sender and receiver do not operate at exactly the same speed.

For example:

- A client may send `10 KB` quickly.
- The server process may be busy handling another request.
- The kernel needs somewhere to hold the received bytes until the application reads them.

Without buffering, the sender and receiver would need to operate in perfect lockstep. Buffers let each side work at different rates within limits.

### 3.2 Buffer is not the same as a message

TCP provides a **reliable, ordered byte stream**, not a message queue.

If the client writes:

```text
"HELLO"
"WORLD"
```

the server is not guaranteed to receive two separate reads containing exactly those strings. It might read:

```text
"HELLOWORLD"
```

or:

```text
"HEL"  "LOWO"  "RLD"
```

The application protocol (HTTP, for example) defines how bytes are divided into messages. TCP only provides an ordered stream of bytes.

### 3.3 Kernel space and user space

A process normally has its own virtual address space, while the kernel manages protected kernel memory.

```text
+--------------------------------------+
| Backend process — USER SPACE         |
|                                      |
| - Node.js / application memory       |
| - HTTP request objects               |
| - TLS library state                  |
| - User-provided read/write buffers   |
+--------------------------------------+
                 ^
                 | system calls / I/O interface
                 v
+--------------------------------------+
| Linux kernel — KERNEL SPACE          |
|                                      |
| - TCP socket structures              |
| - Receive and send memory accounting |
| - TCP state, queues, retransmission  |
| - Network protocol processing        |
+--------------------------------------+
                 ^
                 |
+--------------------------------------+
| NIC / network                        |
+--------------------------------------+
```

A user-space process cannot normally access arbitrary kernel memory directly. System calls and supported I/O interfaces provide controlled ways to exchange data.

---

## 4. Receiving data: client to backend

Assume the TCP connection has already been established and the client sends data to the server.

![Receive Buffers — Kernel Socket Receive Buffer, TCP ACK, and read() Copy](images/socket-receive-buffer.png)
*Figure 1: Lecture diagram showing client data arriving into the kernel Receive Buffer, TCP sending an `ACK` back to the client, and `read()` copying bytes into the backend process (`PID`).*

### 4.1 Step-by-step receive path

1. The client application writes bytes to its socket.
2. The client's networking stack transports the bytes using TCP segments and IP packets.
3. The packets travel across the network.
4. The server NIC receives Ethernet frames.
5. The NIC/driver path places packet data into memory, commonly using **DMA-backed receive buffers**.
6. Linux processes the received packets through its networking stack.
7. IP processing identifies the destination; TCP processing identifies the connection using its 4-tuple connection information.
8. TCP validates sequence information, handles ordering/retransmission as needed, and makes in-order stream data available on the socket.
9. The data is accounted for in the socket's receive memory/buffer.
10. The backend can later read those bytes through the connected socket.

> [!note] Independent Kernel Reception
> The kernel does **not** wait for the backend to call `read()` before it can receive network packets. It receives and processes packets independently, then stores data for the application to consume.

### 4.2 Does the kernel know this is an HTTP request?

No. The TCP layer does not understand `GET /products` or JSON.

At the TCP layer, the payload is simply bytes in a stream. HTTP interpretation happens later in an HTTP implementation.

### 4.3 One connection, one logical receive stream

Each established TCP connection has its own receive state and buffering/accounting. Data received for Client A is not mixed into Client B's TCP stream.

A server may have thousands of connected sockets, each with its own state and pending data.

---

## 5. TCP acknowledgements and receive-window flow control

The lecture uses an example of a receive buffer with a capacity of `1,000` bytes:

- Suppose approximately `500` bytes are currently occupying the receive memory.
- Approximately `500` bytes of capacity remain in this simplified example.
- The receiver can advertise a **receive window** reflecting how much more data it is prepared to accept.

This illustrates **TCP flow control**.

### 5.1 What is the receive window?

The TCP **receive window (`rwnd`)** communicates how much additional data the receiver is currently willing to have in flight, based on its receive capacity.

If the application is slow to read, data can accumulate in the receive buffer. Available receive space shrinks, so the advertised window becomes smaller:

```text
Illustrative receive-buffer capacity: 1000 bytes
+---------------------------------------+
| Received data not yet consumed: 500   |
+---------------------------------------+
| Approximate available capacity: 500   |
+---------------------------------------+
Receiver advertises a window reflecting available receive capacity.
```

*This is only a teaching example. Linux socket memory accounting includes metadata (`sk_buff` overhead), and advertised TCP window behavior includes window scaling and implementation policy — it is not always a simple `configured_size - payload_bytes` calculation.*

### 5.2 TCP ACK and receive window are related but different

- **ACK number:** Acknowledges receipt of sequence-space data up to a point.
- **Receive window (`rwnd`):** Advertises the receiver's current capacity for additional data.

An `ACK` does **not** mean the backend application has already processed the bytes. TCP can acknowledge data once it has accepted it into its TCP receive state; the application may read it later.

### 5.3 What if the application does not read?

If the application is slow:

1. Received data accumulates in the socket receive buffer.
2. Less receive capacity remains.
3. The advertised receive window shrinks.
4. The sender slows down or pauses sending new data temporarily.
5. If the receiver advertises a **zero window**, the sender uses TCP's persist/zero-window probing behavior to discover when the window opens again.

This is **flow control**: it protects a receiver from being overwhelmed by a fast sender.

### 5.4 Flow control versus congestion control

Do not confuse these:

- **Flow control:** Protects the **receiving endpoint**; the receiver advertises its available capacity (`rwnd`).
- **Congestion control:** Protects the **network path** from overload; the sender adjusts transmission based on congestion signals and its congestion window (`cwnd`).

The sender's effective amount of data in flight is constrained by `min(rwnd, cwnd)` (among other protocol constraints).

### 5.5 Delayed acknowledgements

TCP may delay some `ACK`s briefly (typically tens of milliseconds, or until another segment arrives or outbound data can piggyback the ACK) rather than sending an individual `ACK` for every tiny segment.

Do not assume that every received byte causes an immediate individual `ACK`, or that an `ACK` is held until the application calls `read()`. Application consumption and TCP acknowledgement are separate events.

---

## 6. The `read()` system call and the kernel-to-user copy

Now the backend wants to consume the bytes. In a conventional socket I/O path, it calls an operation such as:

```c
ssize_t n = read(client_fd, buffer, sizeof(buffer));
```

or:

```c
ssize_t n = recv(client_fd, buffer, sizeof(buffer), 0);
```

Here:

- `client_fd` identifies the connected socket.
- `buffer` points to memory in the process's **user-space** address space.
- `sizeof(buffer)` is the maximum number of bytes requested in this call.
- `n` is the number of bytes actually returned.

### 6.1 What happens inside `read()`?

Conceptually:

1. The process calls `read()` and enters the kernel through a system call.
2. The kernel checks the socket and the available receive data.
3. If data is available, the kernel **copies** bytes into the user-space buffer supplied by the process.
4. The kernel updates the socket's receive-buffer accounting to reflect consumed data (which can open up `rwnd`!).
5. The system call returns the number of bytes read (`n`).
6. The process resumes with those bytes in its own memory.

```text
BEFORE read()
Kernel space                              User space
+-------------------------------+         +------------------------+
| Socket receive buffer         |         | Application buffer     |
| [ H E L L O W O R L D ]       |         | [ empty ]              |
+-------------------------------+         +------------------------+
                 |
                 +--- read(client_fd, user_buffer, ...) --->

AFTER read()
Kernel space                              User space
+-------------------------------+         +------------------------+
| Socket receive buffer         |         | Application buffer     |
| [ remaining bytes ... ]       |         | [ H E L L O W O R L D ]|
+-------------------------------+         +------------------------+
```

*This diagram is conceptual: `read()` may return only part of the available stream, and Linux's internal packet/page (`sk_buff`) representation is more complex than one flat array.*

### 6.2 Does `read()` always return all requested bytes?

No. A successful `read()` may return fewer bytes than requested — this is completely normal for stream sockets.

For example, the application asks for `4,096` bytes, but only `700` bytes are currently available. It receives `700` bytes, and the HTTP parser/runtime retains the partial data and keeps reading until a complete protocol message arrives.

### 6.3 What if the receive buffer is empty?

It depends on the socket's I/O mode:

- **Blocking socket:** `read()` puts the thread to sleep waiting until data arrives, EOF occurs (`0`), or it is interrupted/errored.
- **Non-blocking socket (`O_NONBLOCK`):** Returns `-1` immediately with `errno = EAGAIN` / `EWOULDBLOCK`.
- **Readiness-based event loop (`epoll`):** Waits for `EPOLLIN`, then calls `read()`/`recv()`.
- **Completion-based async I/O (`io_uring`):** Submits an `IORING_OP_READ` / `IORING_OP_RECV` SQE and later consumes the CQE result.

### 6.4 What does "the kernel can reuse the memory" mean?

Once data has been consumed from the socket receive queue/buffer, the kernel can release or reuse the corresponding receive memory (`sk_buff` / pages) according to its internal ownership and accounting rules.

It does **not** mean the kernel deletes the process's copy. After a successful conventional `read()`, the process owns its own copy in user space.

---

## 7. Why copying costs performance

A conventional socket read copies payload data from kernel-managed receive memory into a user-space buffer; a conventional send copies payload data from user space into kernel-managed send memory:

```text
Receive direction:
  NIC -> kernel packet/socket memory --[ COPY ]--> application memory

Send direction:
  Application memory --[ COPY ]--> kernel socket/send memory -> NIC
```

### 7.1 Why is a copy expensive?

A single memory copy is small and fast, but at high throughput it adds up:

- CPU cycles spent moving bytes (`copy_to_user` / `copy_from_user`).
- Memory bandwidth consumption.
- CPU cache pollution (streaming payload bytes evicts hot application/kernel cache lines).
- Memory allocation and buffer-management overhead.
- Extra work when data is copied across multiple library layers.

For example, on a service moving many gigabytes per second, repeatedly copying every payload consumes a meaningful share of CPU cycles and memory bus bandwidth.

### 7.2 A realistic path can contain more than one copy

Do not imagine that every request is copied exactly once. A real application can copy or transform data across several stages:

1. Kernel socket receive memory → user-space read buffer.
2. TLS library encrypted input buffer → decrypted plaintext buffer.
3. HTTP parser string/header allocations.
4. Application JSON parsing and object creation.
5. Response JSON serialization buffers.
6. TLS record encryption buffer.
7. User-space encrypted response buffer → kernel socket send memory.

Some implementations reuse slab/ring buffers or parse in place; others allocate and copy. The exact count depends on the runtime, library, and code path.

### 7.3 Copying is not automatically bad

Copies simplify ownership, isolation, and memory safety. Zero-copy techniques are powerful in the right workloads, but introduce strict constraints around buffer lifetime, ownership, immutability, and protocol parsing. The goal is not "remove every copy at any cost" — it is to eliminate **expensive bottlenecks** where the workload actually benefits.

---

## 8. Readiness I/O: `select`, `poll`, and `epoll`

A server may manage thousands of connected sockets. Blocking one thread in `read()` per socket doesn't scale when most sockets are idle most of the time.

Readiness APIs solve this by letting an application ask: **Which file descriptors are ready for an I/O operation right now?**

### 8.1 Basic readiness flow

```mermaid
flowchart TD
  A["Backend registers socket FDs (epoll_ctl)"] --> B["Call epoll_wait()"]
  B -->|"No FD ready"| C["Kernel puts calling thread to sleep"]
  C -->|"Network data arrives"| D["Socket receive buffer becomes readable"]
  D --> E["Kernel wakes epoll_wait() with ready FD list"]
  E --> F["Backend calls recv()/read() to copy bytes to user space"]
```

> [!important] Crucial point
> `epoll` reports **readiness**; it does **not** perform the payload read for the application. The application still calls `read()`/`recv()` after readiness is reported.

### 8.2 `select()`

- Monitors fixed-size FD bit-sets.
- Reports which are ready.
- Constrained by `FD_SETSIZE` (typically `1024`) on common implementations.
- Caller must rebuild FD sets every call, and the kernel performs an $O(n)$ scan.

### 8.3 `poll()`

- Also reports readiness using a dynamically sized array of `pollfd` structs.
- Avoids `select()`'s fixed `FD_SETSIZE` cap.
- Caller supplies the descriptor array on every call and kernel still scans $O(n)$ descriptors.

### 8.4 `epoll` on Linux

- Designed for monitoring tens of thousands of file descriptors efficiently.
- Application registers interest persistently in a kernel interest list (`epoll_ctl()`), and `epoll_wait()` returns only active/ready events ($O(k)$ ready list). *(Cannot monitor regular disk files — fails with `EPERM`.)*
- Supports two trigger modes:
  - **Level-triggered (LT, default):** As long as unread bytes remain in the receive buffer, `epoll_wait()` keeps reporting readiness.
  - **Edge-triggered (`EPOLLET`):** Notification fires only when something changes (for example, new data arrives). Must use non-blocking sockets and drain `read()`/`recv()` until `EAGAIN`, or leftover bytes will stall without new notifications.

### 8.5 Readiness is not completion

- **`epoll` (Readiness):** *"This socket should be readable/writable without blocking right now."* (App still invokes `read()`/`write()`.)
- **`io_uring` (Completion):** *"The submitted operation has completed; here is its byte count/result."*

---

## 9. `io_uring`: submitting reads and receiving completions

`io_uring` is a Linux asynchronous I/O interface built around two ring buffers shared between user space and the kernel:

- **Submission Queue (SQ):** The application writes I/O requests (**SQEs**) here.
- **Completion Queue (CQ):** The kernel writes operation results (**CQEs**) here.

### 9.1 Conceptual read flow

```mermaid
sequenceDiagram
  participant App as Backend Process
  participant SQ as Submission Queue (SQ)
  participant K as Linux Kernel
  participant CQ as Completion Queue (CQ)

  App->>App: Prepare read SQE (fd, buffer, length, user_data)
  App->>SQ: Place SQE into Submission Queue
  App->>K: io_uring_enter() (or SQPOLL)
  K->>K: Wait for socket data if needed, copy available bytes into user buffer
  K->>CQ: Post CQE (user_data + byte count res or -errno)
  App->>CQ: Reap CQE and process received bytes
```

The backend does not sit inside a blocking `read()` while waiting for data; it can work on other tasks or reap completions in batches.

### 9.2 What if no socket data is available yet?

For an asynchronous read/recv SQE (`IORING_OP_READ` / `IORING_OP_RECV`), the kernel checks if the receive buffer has bytes. If empty, it arms an internal poll hook on the socket and **keeps the SQE pending asynchronously** while returning control to userspace until socket data arrives (subject to flags/options).

*Note: `io_uring` does not mean every operation runs on a separate background thread or avoids waiting internally. When an operation would really block, it can be handed to kernel worker threads (`io-wq`).*

### 9.3 What is shared between user space and kernel space?

The `io_uring` interface shares ring memory for **SQEs, CQEs, and ring indices**, reducing syscall/dispatch overhead.

**However, shared SQ/CQ rings do NOT mean socket payload data is automatically zero-copy.** For a normal `IORING_OP_RECV` / `IORING_OP_READ`, the kernel still copies payload bytes from socket buffers into the user-space buffer specified in your SQE.

### 9.4 Registered buffers and provided buffers

`io_uring` offers specialized buffer optimizations:

- **Registered buffers (`IORING_REGISTER_BUFFERS`):** User memory pages are pinned/registered with the kernel once ahead of time, reducing repeated per-I/O page-pinning setup overhead. They are used by specific operations such as `IORING_OP_READ_FIXED`/`WRITE_FIXED`, not by a plain `recv`.
- **Provided buffers / Buffer rings:** User space provides a pool of receive buffers; when packet data arrives, the kernel automatically picks an available buffer from the ring and reports its buffer ID in the CQE.
- **Zero-copy send/receive features:** Specific opt-in operations (e.g., `IORING_OP_SEND_ZC`) can reduce payload copies under strict kernel requirements, separate from ordinary `io_uring` reads.

### 9.5 Multishot operations

Some `io_uring` operations support **multishot** (`IORING_RECV_MULTISHOT`, `IORING_ACCEPT_MULTISHOT`), allowing **one submitted SQE** to keep producing multiple CQEs (`IORING_CQE_F_MORE` set) as packets or connections arrive, cutting submission syscall overhead even further. Multishot accept needs Linux 5.19+; multishot receive needs 6.0+ and must be used with provided buffers, because the application cannot know in advance how many buffers will be needed.

### 9.6 `epoll` versus `io_uring`

| Aspect | `epoll` | `io_uring` |
| --- | --- | --- |
| Main model | Readiness notification | Operation submission + completion |
| Application asks | "Which FD is ready?" | "Perform this I/O operation and tell me when done." |
| Payload read | Requires a subsequent `read()` / `recv()` syscall | Can be the submitted SQE operation itself |
| Shared rings | No shared SQ/CQ ring pair like `io_uring` | Shared SQ/CQ ring buffers |
| Completion result | Readiness flag (`EPOLLIN`), not byte count | CQE contains actual byte count / FD / `-errno` |
| Typical benefit | Efficiently monitor many concurrent sockets | Batched async I/O, lower syscall overhead, native file + socket async ops |

Neither interface automatically makes an application fast — memory management, CPU work, TLS, HTTP parsing, and database latency still dominate real-world services.

---

## 10. Zero-copy: what it means and what it does not mean

**Zero-copy** is a family of techniques intended to skip one or more CPU payload-copy steps between memory regions or layers. It does **not** mean zero bytes are ever moved by DMA or touched anywhere; it means a specific copy in a specific path is eliminated.

### 10.1 Conventional receive

```text
NIC / kernel-managed receive memory
  |
  | CPU copy during read()/recv()
  v
User-space buffer
```

### 10.2 Conventional send

```text
User-space response buffer
  |
  | CPU copy during send()/write()
  v
Kernel socket send memory
  |
  v
NIC
```

### 10.3 Why shared or registered buffers can help

Letting components refer safely to shared/registered pages can avoid extra copies, but raises hard systems questions:

- Who owns the buffer at each instant?
- When may the application safely reuse or mutate it?
- When has the NIC/kernel finished transmitting from those pages?
- Can the memory stay pinned (`RLIMIT_MEMLOCK`)?
- Does the chosen kernel API/operation support it?

### 10.4 Important Linux examples

- **`sendfile()`:** Transfers file bytes straight to a socket inside kernel space without reading into a user-space buffer first.
- **`splice()`:** Moves bytes between supported FDs via a kernel pipe without copying into normal user-space memory.
- **`MSG_ZEROCOPY`:** Reduces user-to-kernel copies for large socket sends, requiring the `SO_ZEROCOPY` socket option and asynchronous completion notifications on the socket error queue before the buffers can be reused. It is usually worth it only for large sends (about 10 KB or more).
- **`io_uring` zero-copy / registered / provided buffers:** Specific opt-in kernel ops and buffer pools reduce setup or send copies on supported kernels — ordinary `io_uring` is *not* automatically zero-copy.

### 10.5 TLS complicates zero-copy

TLS must encrypt plaintext into ciphertext and decrypt ciphertext into plaintext. That cryptographic transformation requires touching bytes and writing transformed output buffers — so plain `sendfile()` cannot be used for HTTPS with user-space TLS. **Kernel TLS (`kTLS`)** moves record encryption into the kernel and makes `sendfile()` possible again; with NIC hardware offload, even the extra encrypted copy in kernel memory can be avoided.

---

## 11. TLS: where encryption and decryption happen

This is one of the most important parts of the lecture.

When a client connects using HTTPS, application data is protected by **TLS**. TCP transports opaque TLS record bytes; TCP itself never encrypts HTTP.

### 11.1 TCP versus TLS versus HTTP

```text
HTTP: GET /api/products HTTP/1.1
  |
  v
TLS: encrypts/authenticates application data into TLS records
  |
  v
TCP: transports an ordered byte stream
  |
  v
IP: routes packets
  |
  v
Ethernet/Wi-Fi: link-layer frame delivery
```

TCP knows nothing about `GET`, headers, or JSON — only ordered stream bytes.

### 11.2 Common user-space TLS receive path

For a typical HTTPS server using a user-space TLS library (such as OpenSSL):

1. Encrypted TLS record bytes arrive from the network.
2. Linux TCP validates sequence numbers and buffers stream bytes in the socket receive buffer.
3. The runtime reads encrypted bytes into user space (`read()`/`recv()`).
4. The TLS library parses TLS records, authenticates the MAC/AEAD tag, and decrypts them using negotiated session traffic keys.
5. Plaintext HTTP bytes are handed to the HTTP parser.

```text
Network
  |
  v
NIC + Linux TCP
  |
  v
Kernel socket receive buffer
  |
  | read()/recv() or async receive
  v
User-space encrypted TLS bytes
  |
  v
TLS library: record processing + authentication + decryption
  |
  v
Plaintext HTTP bytes
  |
  v
HTTP parser
  |
  v
Request object / application handler
```

### 11.3 Where does the symmetric key come from?

During the **TLS handshake**, client and server authenticate and run ephemeral key exchange (such as ECDHE) to derive per-session symmetric traffic secrets/keys. The server does **not** use one static shared key for every visitor; each connection holds negotiated cryptographic state (traffic keys, record sequence counters — see [[6-TLS-Protocol|TLS Protocol]]).

### 11.4 Does the Linux kernel perform TLS decryption?

In the common user-space TLS arrangement, **no** — TLS decryption happens in user space (OpenSSL, BoringSSL, Rustls, etc.), not inside TCP.

However, three architectures change that boundary:

- **`kTLS` (Kernel TLS):** After user space completes the TLS handshake, keys are handed to the kernel so Linux performs symmetric record encryption/decryption (allowing `sendfile()` over HTTPS!).
- **Hardware TLS offload:** Supported NICs handle TLS crypto in hardware.
- **Reverse proxy TLS termination:** Nginx, Envoy, HAProxy, or Cloudflare terminates TLS at the edge and forwards plain HTTP (or re-encrypted traffic) upstream.

### 11.5 Common Node.js HTTPS arrangement

In Node.js, `node:https` / `node:tls` wraps OpenSSL in C++ bindings inside the runtime, exposing decrypted plaintext bytes to Node's HTTP parser. Behind an edge reverse proxy, Node often receives plain HTTP over a private VPC/loopback connection instead.

---

## 12. HTTP parsing and the job of Node.js and Express

After TLS decryption (for HTTPS), the HTTP parser receives plaintext HTTP bytes, e.g.:

```http
POST /api/orders HTTP/1.1
Host: api.example.com
Content-Type: application/json
Content-Length: 33
Authorization: Bearer <token>

{"productId":"P100","quantity":2}
```

The parser must extract:

- **Method:** `POST`
- **Request target/path:** `/api/orders`
- **HTTP version:** `HTTP/1.1`
- **Headers:** `Host`, `Content-Type`, `Content-Length`, `Authorization`
- **Message framing:** Finding `\r\n\r\n` separating headers from body, then tracking `Content-Length` or `Transfer-Encoding: chunked` bytes for the body.

### 12.1 Parsing is not the same as receiving

A single `read()` can deliver half a header:

```http
POST /api/orders HTTP/1.1
Host: api.example.com
Content-T
```

The HTTP parser (`llhttp` in Node.js) is stateful: it retains partial header fragments across multiple `read()` cycles until the complete headers and body arrive.

### 12.2 What does Node.js do?

1. OS (`epoll`/`kqueue`/`IOCP`) reports socket readability or async read completion.
2. Node's networking layer (`libuv` + C++ bindings) reads socket bytes.
3. If HTTPS is terminated in Node, the TLS layer decrypts records.
4. Node's HTTP parser (`llhttp`) parses HTTP framing.
5. Node constructs `http.IncomingMessage` (`req`) and `http.ServerResponse` (`res`).
6. Node emits the `"request"` event so your callback executes.

### 12.3 What does Express do?

**Express** is a user-space web framework running on top of Node's `http`/`https` server — it never touches NIC frames, sockets, or raw TCP segments. It adds:

- Routing (`app.get`, `app.post`, routers)
- Middleware pipeline execution
- Convenience getters/methods (`req.params`, `req.query`, `req.get()`, `res.status()`, `res.json()`, `res.send()`)
- Error-handling middleware

```javascript
import https from "node:https";
import fs from "node:fs";
import express from "express";

const app = express();
app.use(express.json());

app.post("/api/orders", async (req, res) => {
  const { productId, quantity } = req.body;
  // Application logic begins here: validate input, check permissions, query DB.
  res.status(201).json({ message: "Order created", productId, quantity });
});

https
  .createServer(
    {
      key: fs.readFileSync("./server-key.pem"),
      cert: fs.readFileSync("./server-cert.pem"),
    },
    app
  )
  .listen(443);
```

### 12.4 Does Express itself decrypt TLS?

No. Node's `https`/`tls` server decrypts TLS, Node's HTTP server parses plaintext HTTP, and Express simply receives `req` and `res` objects.

### 12.5 Does Express automatically parse every request body?

No. Body parsing depends on middleware (`express.json()`, `express.urlencoded()`, etc.) matching the `Content-Type` header. Without parsing middleware, `req.body` stays undefined/unparsed.

---

## 13. Sending data: backend to client

Suppose a handler finishes and calls:

```javascript
res.status(200).json({
  success: true,
  products: [
    { id: "P100", name: "Keyboard" },
    { id: "P101", name: "Mouse" },
  ],
});
```

![Send Buffers — Application send() Copy into Kernel Send Buffer, Transmission, and ACK](images/socket-send-buffer.png)
*Figure 2: Lecture diagram showing the backend (`PID`) copying response bytes into the kernel Send Buffer via `send()`, TCP transmitting data to the client, and the client returning an `ACK` so the send buffer can release acknowledged bytes.*

### 13.1 Step-by-step send path

1. Application calls `res.json(...)`.
2. Express/Node serializes the JS object into a JSON string/Buffer.
3. Node HTTP constructs the status line (`HTTP/1.1 200 OK`), response headers (`Content-Type`, `Content-Length`), and body framing.
4. If HTTPS is active in-process, TLS encrypts/authenticates the HTTP bytes into TLS records.
5. Runtime calls `send()`/`write()` (or submits an async send).
6. In the conventional path, the kernel copies supplied bytes into kernel socket send memory (`sk_buff`).
7. TCP applies sequence numbers, flow control (`rwnd`), congestion control (`cwnd`), and retransmission timers.
8. IP/NIC/driver builds packets and transmits Ethernet/Wi-Fi frames onto the wire.
9. Client kernel reassembles the TCP stream; client TLS decrypts; client HTTP parses the response.

### 13.2 What does `send()` returning mean?

A successful `send()` return **only** means the local OS accepted those bytes into its kernel send-side path. It does **not** mean:

- The NIC finished transmitting the bytes onto the wire.
- The remote host received them.
- The remote application read them.
- The user saw the UI update.

Also, on a non-blocking socket `send()` can do a **partial write** (accepting fewer bytes than requested when send buffers are nearly full), which runtimes handle by keeping the unwritten tail and sending it later. If there is no space at all it returns `EAGAIN`; a blocking socket instead sleeps until space is available.

### 13.3 Kernel send buffer

The kernel retains unacknowledged sent bytes inside its socket send memory **until the peer's TCP `ACK` arrives**, because TCP may need to retransmit lost segments! Once `ACK` confirms delivery, the kernel frees that send-buffer space.

---

## 14. Send buffering, TCP segmentation, and Nagle's algorithm

### 14.1 TCP is a byte stream

If an app performs two sequential writes:

```c
send(fd, "A", 1, 0);
send(fd, "B", 1, 0);
```

the peer might read `"AB"` in a single `recv()`. TCP never preserves `send()` boundaries as message boundaries.

### 14.2 MSS

**Maximum Segment Size (MSS)** is the largest TCP payload allowed inside a single TCP segment (excluding IP and TCP headers), advertised by each side in its `SYN` during the 3-way handshake (each direction can differ) and usually derived from the MTU (e.g., `1,460` bytes on standard `1,500`-byte Ethernet MTU with 20B IPv4 + 20B TCP; TCP options such as timestamps reduce the usable payload a bit more).

### 14.3 Nagle's algorithm

**Nagle's algorithm** reduces tiny-packet overhead by coalescing small outbound writes: when unacknowledged data (`< MSS`) is already in flight, TCP holds subsequent small writes briefly until either an `ACK` arrives or enough data accumulates to send a full-sized segment.

- **Pros:** Dramatically cuts header-to-payload overhead for chattier small writes.
- **Cons:** Can interact poorly with **Delayed ACK** on request/response protocols, introducing `40–200 ms` latency stalls!

### 14.4 `TCP_NODELAY`

Setting socket option **`TCP_NODELAY`** disables Nagle's algorithm so small writes flush immediately without coalescing delays — a classic **latency vs packet-efficiency trade-off**. Many HTTP servers, RPC libraries, and clients set it by default: `curl` does, and so does Node's `http` server (`noDelay: true` since Node 18). A plain Node `net` socket still has Nagle enabled until you call `socket.setNoDelay()`.

### 14.5 Do not confuse Nagle with "wait until MSS is full"

Nagle's rule only buffers small writes *while earlier data remains unacknowledged*; if no unacknowledged data is in flight, even a 1-byte write transmits right away! Other mechanisms (socket corking `TCP_CORK`, segmentation offloads `TSO`/`GSO`) also affect exact segment boundaries.

---

## 15. Backpressure: what happens when one side is too slow?

**Backpressure** lets a slower consumer force an upstream producer to slow down instead of crashing with unbounded memory growth.

### 15.1 Slow backend reading

```text
Client sends quickly
  |
  v
Server kernel receive buffer fills
  |
  v
Available TCP receive window (rwnd) shrinks toward 0
  |
  v
Client is flow-controlled / sending pauses automatically
```

### 15.2 Slow client reading

```text
Backend writes response quickly
  |
  v
Server send buffer fills with unacknowledged data
  |
  v
Client reads slowly -> Client rwnd shrinks
  |
  v
Server TCP pauses -> send() returns EAGAIN (or async runtime stops flushing)
```

### 15.3 Backpressure in Node.js streams

In Node.js streams, `writable.write(chunk)` returns `false` when the internal user-space `highWaterMark` buffer is full (often because the underlying socket send buffer is backed up). Producers must pause writing until the `"drain"` event fires — otherwise user-space RAM balloons uncontrollably!

### 15.4 Why backend engineers should care

Ignoring backpressure causes:

- Runaway RSS/heap memory growth (`OOMKilled`).
- Garbage-collection latency spikes.
- Slow/malicious clients tying up server RAM indefinitely.
- Cascading timeouts under heavy load.

---

## 16. Complete example: one HTTPS API request and response

Assume:

- Client calls `https://api.example.com/api/products/P100`.
- TCP connection is already established.
- TLS is terminated directly by Node.js HTTPS.
- HTTP/1.1 is used.

### 16.1 Client sends the request

```http
GET /api/products/P100 HTTP/1.1
Host: api.example.com
Accept: application/json
Authorization: Bearer example-token
```

Protected inside TLS records over TCP.

### 16.2 Full receive and processing sequence

- **Step 1 — Client application:** Builds HTTP request.
- **Step 2 — Client TLS:** Encrypts & authenticates HTTP bytes into TLS records using negotiated session traffic keys.
- **Step 3 — Client TCP/IP:** Segments TLS stream and routes IP packets.
- **Step 4 — Network and server NIC:** Ethernet frames arrive; NIC/driver writes packet bytes via DMA.
- **Step 5 — Linux network stack:** Processes IP/TCP headers, verifies checksums/sequence numbers, matches the 4-tuple socket.
- **Step 6 — Socket receive buffer:** Encrypted TLS stream bytes wait in the server socket receive buffer; TCP sends `ACK` back.
- **Step 7 — Node.js reads socket data:** `epoll_wait()` reports `EPOLLIN` → `read()`/`recv()` copies encrypted bytes into user space.
- **Step 8 — TLS decryption:** Node's OpenSSL binding verifies AEAD auth tags and decrypts records into plaintext HTTP bytes.
- **Step 9 — HTTP parsing:** `llhttp` parses `GET`, `/api/products/P100`, `Host`, `Accept`, `Authorization` and builds `IncomingMessage` + `ServerResponse`.
- **Step 10 — Express middleware & route:** Auth/routing runs; product service/DB fetches product `P100`.
- **Step 11 — Application builds JSON:** `{ "id": "P100", "name": "Mechanical Keyboard", "price": 2499 }` passed to `res.json()`.

### 16.3 Full send sequence

- **Step 12 — JSON serialization:** JS object serialized to UTF-8 JSON bytes.
- **Step 13 — HTTP response construction:** Prepending `HTTP/1.1 200 OK`, `Content-Type: application/json`, `Content-Length`, etc.
- **Step 14 — TLS encryption:** Node OpenSSL encrypts response HTTP bytes into TLS records.
- **Step 15 — Socket send:** `write()`/`send()` submits encrypted bytes to the connected socket FD.
- **Step 16 — Kernel send buffer and TCP:** Kernel copies bytes into send buffer, assigns sequence numbers, enforces `rwnd`/`cwnd`, retains until peer `ACK`.
- **Step 17 — NIC transmission:** Driver/NIC transmits Ethernet frames.
- **Step 18 — Client receives & decrypts:** Client TCP reassembles stream; client TLS authenticates & decrypts records.
- **Step 19 — Client parses HTTP:** Client parses status, headers, and JSON payload.

### 16.4 One complete diagram

```mermaid
sequenceDiagram
  participant C as Client (TLS + HTTP)
  participant K as Server Kernel (NIC + TCP Buffers)
  participant N as Node.js (libuv + OpenSSL + llhttp)
  participant E as Express App Handler

  C->>K: Encrypted TLS Records (HTTPS GET Request)
  K-->>C: TCP ACK + Advertised rwnd
  Note over K: Bytes wait in Socket Receive Buffer
  K->>N: epoll EPOLLIN -> read() copies encrypted bytes to user space
  N->>N: OpenSSL decrypts TLS -> llhttp parses HTTP
  N->>E: Emit req / res to Express Middleware & Route
  E->>N: res.status(200).json(product)
  N->>N: Serialize JSON -> Build HTTP -> OpenSSL encrypts TLS
  N->>K: write() / send() copies encrypted response to Send Buffer
  K->>C: TCP segments transmitted via NIC
  C-->>K: TCP ACK frees Kernel Send Buffer
```

### 16.5 Where are the copies in this example?

1. NIC/driver receives frames via **DMA** into kernel memory *(not a CPU `memcpy` to user space)*.
2. `read()` copies encrypted bytes from kernel socket receive memory → user-space buffer.
3. TLS decryption reads encrypted buffer → writes plaintext buffer.
4. HTTP parser / V8 creates strings & objects.
5. Response JSON serialization creates response bytes.
6. TLS encryption reads plaintext response → writes encrypted TLS records.
7. `write()`/`send()` copies encrypted bytes from user space → kernel socket send buffer.

*(Note: Actual counts depend on buffer pooling, scatter/gather `writev`, `kTLS`, or zero-copy paths.)*

---

## 17. Where the work happens: kernel, runtime, library, and application

| Task | Who does it |
| --- | --- |
| Receive Ethernet frames | NIC + driver |
| DMA receive handling | NIC + driver + memory subsystem |
| IP/TCP processing | Linux kernel |
| TCP connection state and ordering | Linux kernel |
| Socket receive/send buffering | Linux kernel |
| `read()` / `recv()` / `send()` syscalls | Kernel interface, invoked by runtime/application |
| Async event-loop scheduling | Runtime + OS readiness/completion interface (`epoll` / `io_uring`) |
| TLS record decryption/encryption | TLS implementation (commonly user space; `kTLS`/NIC offload or reverse proxy otherwise) |
| HTTP parsing | HTTP implementation in runtime (`llhttp` in Node.js) |
| Express routing and middleware | Express |
| Authentication & authorization logic | Application / middleware |
| Database query | Application + database client + database server |
| JSON serialization | Runtime / framework / application libraries |
| TCP segmentation & retransmission | Linux kernel TCP stack |
| Physical frame transmission | Driver + NIC |

### A useful mental model

```javascript
app.get("/api/products/:id", async (req, res) => {
  const product = await productService.getById(req.params.id);
  res.json(product);
});
```

Before this 4-line callback ever runs, the OS and runtime already handled connection setup, packet reception, DMA, socket buffering, I/O scheduling, TLS decryption, HTTP parsing, and object allocation. **The framework hides complexity; it does not make that complexity disappear.**

---

## 18. Important corrections and common misconceptions

- **18.1 "The kernel receives data only when the application calls `read()`"** → *Incorrect.* Kernel TCP receives and buffers packets asynchronously regardless of whether `read()` has been called yet.
- **18.2 "An `ACK` means the application processed the request"** → *Incorrect.* TCP `ACK` only confirms receipt of sequence-space bytes by the peer TCP stack — never Express route execution or DB commit.
- **18.3 "TCP preserves each `send()` call as a separate message"** → *Incorrect.* TCP is an unframed byte stream; writes may coalesce or split arbitrarily.
- **18.4 "A successful `send()` means the client received the response"** → *Incorrect.* It usually means the local OS accepted bytes into its send path.
- **18.5 "`epoll` reads the data for us"** → *Incorrect.* `epoll` reports readiness (`EPOLLIN`/`EPOLLOUT`); the app still calls `read()`/`recv()`.
- **18.6 "`io_uring` is automatically zero-copy"** → *Incorrect.* Shared SQ/CQ rings reduce system-call overhead, not payload copies unless opt-in zero-copy features are used.
- **18.7 "All HTTPS decryption happens in the Linux kernel"** → *Incorrect* for the typical user-space TLS path (`OpenSSL` in Node/Python/Go). `kTLS`, NIC offload, or reverse proxies alter that boundary.
- **18.8 "Express receives raw packets"** → *Incorrect.* Express consumes Node's parsed `IncomingMessage`/`ServerResponse` abstractions.
- **18.9 "The receive buffer is the same as the accept queue"** → *Incorrect.* Accept queue holds completed connections awaiting `accept()`; receive buffer holds incoming stream bytes on an accepted/established socket.
- **18.10 "The kernel always waits until one full MSS is available before sending"** → *Incorrect.* Nagle's algorithm only coalesces small writes while earlier data remains unacknowledged.

---

## 19. Practical experiments and Linux commands

### 19.1 Inspect listening and established sockets

```bash
ss -ltn
ss -tn
```

- `-l`: listening sockets, `-t`: TCP, `-n`: numeric IPs/ports.

### 19.2 Inspect socket memory information

```bash
ss -tinm
```

Look for `skmem`, `rb` (receive buffer), and `tb` (transmit/send buffer) accounting fields.

### 19.3 Inspect a process's file descriptors

```bash
ls -l /proc/<PID>/fd
```

Socket descriptors typically appear as symlinks to `socket:[inode]`.

### 19.4 Trace socket-related system calls

```bash
strace -f -e trace=network,read,write,epoll_wait -p <PID>
```

Shows `accept4`, `recvfrom`, `sendto`, `read`, `write` in live processes (use carefully in production due to tracing overhead).

### 19.5 Inspect TCP statistics

```bash
nstat -az
```

### 19.6 Observe packets

```bash
sudo tcpdump -ni any 'tcp port 443'
```

*(Note: HTTPS application data inside packets remains encrypted on the wire unless decrypted in a proxy/test setup.)*

### 19.7 Observe a simple local HTTP exchange

Terminal 1:

```bash
node server.js
```

Terminal 2:

```bash
curl -v http://127.0.0.1:8080/
```

Start with plain HTTP to inspect socket I/O and framing cleanly before layering on TLS.

---

## 20. Glossary

- **Buffer:** Temporary memory used to hold data while it waits to be consumed or transmitted.
- **Socket:** Kernel-managed communication endpoint.
- **Receive buffer:** Per-socket memory/accounting for peer data received by TCP but not yet consumed via `read()`.
- **Send buffer:** Per-socket memory/accounting for outbound data queued for TCP transmission/retransmission.
- **User space:** Virtual memory and execution domain of ordinary backend processes.
- **Kernel space:** Protected operating-system memory and kernel code.
- **`read()` / `recv()`:** System calls reading available bytes from a socket FD into a user buffer.
- **`send()` / `write()`:** System calls writing application bytes from a user buffer into the kernel send path.
- **`DMA`:** Direct Memory Access; NIC writes/reads packet memory without CPU byte-by-byte copying.
- **`ACK`:** TCP acknowledgement of received sequence-space bytes.
- **`rwnd`:** TCP receive window advertised by the receiver (flow control).
- **`cwnd`:** TCP congestion window maintained by the sender (congestion control).
- **`MSS`:** Maximum Segment Size — largest TCP payload in one segment.
- **Readiness I/O:** Notification model telling the app an FD is readable/writable without blocking (`select`, `poll`, `epoll`).
- **`epoll`:** Scalable Linux readiness-notification interface.
- **Completion I/O:** Model where the app submits an I/O op and later reaps its result (`io_uring`, Windows `IOCP`).
- **`io_uring`:** Linux asynchronous I/O interface built on shared SQ and CQ rings.
- **`SQE` / `CQE`:** Submission Queue Entry / Completion Queue Entry in `io_uring`.
- **Zero-copy:** Techniques avoiding specific user↔kernel payload memory copies along a data path.
- **`TLS` / `kTLS`:** Transport Layer Security (usually user space) vs Kernel TLS offloading symmetric record crypto to Linux.
- **HTTP parser:** Stateful component interpreting HTTP framing, headers, and bodies from raw byte streams.
- **Backpressure:** Flow-control/buffering signal forcing fast producers to slow down when consumers fall behind.
- **Nagle's algorithm:** TCP rule coalescing small outbound writes while unacknowledged data is in flight (disabled via `TCP_NODELAY`).

---

## 21. Knowledge-check questions

Try answering these before reading the answers below:

1. After the TCP handshake completes, has the backend necessarily read an HTTP request?
2. What is the difference between the accept queue and a socket receive buffer?
3. Why can the kernel receive TCP data before the application calls `read()`?
4. What is a buffer, and why do network stacks need buffers?
5. Does TCP preserve the boundaries of individual application `send()` calls?
6. What does a TCP `ACK` confirm? Does it prove that Express processed the request?
7. What happens when the backend does not read from a socket and its receive buffer fills?
8. What is the difference between TCP receive-window flow control and congestion control?
9. What happens during a conventional `read()` from a socket?
10. Why can a conventional socket read involve a kernel-to-user-space copy?
11. What does `epoll` report: readiness or completion of the read?
12. What is the difference between `epoll` and `io_uring`?
13. What are the Submission Queue and Completion Queue?
14. Does using `io_uring` automatically eliminate payload copies?
15. In a common HTTPS server, where are TLS records decrypted?
16. What does the HTTP parser do after TLS decryption?
17. What does Express add on top of Node's HTTP implementation?
18. Does a successful `send()` prove that the remote application received the bytes?
19. What is Nagle's algorithm trying to optimize?
20. Why can ignoring backpressure increase memory use?

### Short answers

1. No. The handshake establishes TCP; request reading and processing are separate.
2. The accept queue holds completed connections awaiting `accept()`; a receive buffer holds stream data for an already-established connection.
3. Kernel packet/TCP processing runs independently and queues received stream data.
4. A temporary holding area; it absorbs speed differences between producers and consumers.
5. No. TCP is an unframed byte stream.
6. TCP receipt of sequence-space data — not application processing.
7. Receive capacity shrinks; advertised `rwnd` drops toward zero and the sender slows or pauses.
8. `rwnd` protects the receiving endpoint; `cwnd` protects the network path from congestion.
9. The kernel copies available bytes into the user buffer and returns the byte count (or blocks/returns `EAGAIN`).
10. Kernel space and user space are separate protected virtual address domains in the conventional I/O path.
11. Readiness.
12. `epoll` reports readiness (app calls `read()` afterward); `io_uring` lets the app submit I/O operations and receive completion results.
13. SQ carries operation requests (`SQE`); CQ carries operation results (`CQE`).
14. No.
15. Commonly in the user-space TLS library/runtime (`OpenSSL`); `kTLS`, NIC offload, or edge proxies alter that boundary.
16. It interprets HTTP request/response framing, method, path, headers, and body.
17. Routing, middleware pipeline, `req`/`res` helpers, and web framework conveniences.
18. No — it usually only means the local OS accepted those bytes into its send path.
19. Reducing tiny TCP segment overhead by coalescing small writes while data is unacknowledged.
20. Queues/buffers accumulate data faster than downstream consumers can drain them.

### Final mental model

```text
RECEIVE:
  Network -> NIC -> Linux TCP -> socket receive buffer -> read/recv or async receive
  -> TLS decrypt (HTTPS) -> HTTP parse -> Node request object -> Express middleware/route -> application logic

SEND:
  Application result -> JSON serialization -> HTTP response construction -> TLS encrypt (HTTPS)
  -> write/send or async send -> kernel send path -> TCP/IP -> NIC -> Network
```

Remember these four boundaries:

1. **TCP** transports an ordered byte stream; it does not understand HTTP.
2. **The kernel** manages packets, TCP, socket state, and socket buffering.
3. **TLS and HTTP implementations** turn encrypted transport bytes into plaintext protocol messages and structured request/response abstractions.
4. **Express and your application** handle middleware, routes, permissions, business logic, and the response you want to return.

---

## 22. What happens to a process when `read()` blocks?

The lecture makes an important OS point: if an application calls a blocking `read()` on a socket and no data is available, the calling thread does **not** keep burning CPU while it waits.

### 22.1 The blocking sequence

```text
Backend thread calls read(socket_fd, ...)
  |
  v
Is data available now?
  |-- YES --> Copy available bytes into user buffer --> read() returns
  |
  +-- NO  --> Kernel places calling thread into a waiting/sleeping state
                |
                v (Thread is NOT runnable on a CPU while waiting)
              NIC receives network data
                |
                v
              Kernel processes TCP and places bytes into socket receive buffer
                |
                v
              Kernel marks waiting thread runnable (wakes it)
                |
                v
              Scheduler eventually gives thread CPU time -> read() copies data & returns
```

### 22.2 Important distinction: waking is not the same as running

When data arrives, the kernel marks the waiting thread **runnable**. That does not mean it executes instantaneously — the OS scheduler decides *when* it next gets CPU time based on priorities and system load. While sleeping, other threads freely use the CPU.

### 22.3 What does "removed from the CPU" mean?

- The CPU schedules and executes a **thread**, not an entire process as one unit.
- A thread waiting on an empty blocking `read()` sleeps off-CPU until woken.
- In a multithreaded process, one thread blocked inside `read()` does not freeze other runnable threads.

### 22.4 Blocking versus readiness vs completion

- **Blocking:** `Thread -> read() -> sleep if empty -> wake when data arrives -> return`
- **Readiness (`epoll`):** `Register FD interest -> epoll_wait() -> kernel reports readable -> app calls read()`
- **Completion (`io_uring`):** `Submit read SQE -> kernel executes/waits -> post CQE result when complete`

---

## 23. I/O mechanisms across operating systems

Different operating systems expose different low-level event/completion primitives underneath cross-platform runtimes (Node.js/libuv, Go, Java):

- **Linux:**
  - *APIs:* `select`, `poll`, `epoll`, `io_uring`
  - *Model:* `select`/`poll`/`epoll` are readiness-oriented; `io_uring` supports submission + completion.
- **macOS / BSD family:**
  - *APIs:* `select`, `poll`, `kqueue`
  - *Model:* `kqueue` is an event-notification facility used for scalable readiness-style event loops.
- **Windows:**
  - *APIs:* I/O Completion Ports (**`IOCP`**), overlapped I/O
  - *Model:* Completion-oriented — operations are submitted and finished completions are dequeued later.

### 23.1 `select()` is not an Apple-only mechanism

`select()` is a classic portable POSIX API available on Linux, macOS/BSD, and Windows (with Winsock details).

### 23.2 `kqueue`

`kqueue` is the scalable event-notification mechanism on BSD and macOS, analogous to Linux `epoll`.

### 23.3 Windows I/O Completion Ports (`IOCP`)

`IOCP` pairs with overlapped I/O on Windows to provide a kernel-managed completion queue rather than just socket readiness flags.

### 23.4 Why this matters to backend developers

Runtimes like Node.js (`libuv`) or Go (`netpoller`) expose one portable async API to developers while wrapping `epoll` (Linux), `kqueue` (macOS), and `IOCP` (Windows) underneath. Never assume every OS runs `epoll` under the hood!

---

## 24. The lecture's Telnet `ls` example and Nagle's algorithm

Imagine a Telnet session where a user types `l`, `s`, `Enter`, producing tiny 1-byte application writes.

### 24.1 Why tiny writes can be inefficient

A segment carrying 1 byte of payload still pays full TCP + IP header overhead (typically 40+ bytes for IPv4):

```text
Less efficient example (illustrative):
  [TCP/IP headers | 'l']  [TCP/IP headers | 's']  [TCP/IP headers | Enter]

Potentially more efficient grouping:
  [TCP/IP headers | 'l' 's' 'Enter']
```

### 24.2 What Nagle's algorithm is trying to do

When small writes occur while prior data remains unacknowledged, Nagle's algorithm holds small writes briefly so they can coalesce rather than flooding the network with tiny packets. *(Note: the "wait up to an MSS" explanation is a beginner-friendly intuition, not an unconditional full-MSS wait rule.)*

### 24.3 What is MSS?

**Maximum Segment Size (`MSS`)** is the maximum TCP payload size per segment (excluding IP and TCP headers) — distinct from the full Ethernet MTU frame size.

---

## 25. The lecture's `curl` example and the latency trade-off

The instructor mentions that `curl` disables Nagle's algorithm (`TCP_NODELAY`) so small outbound requests are sent promptly instead of waiting for Nagle coalescing:

- **Nagle enabled (default):** Prioritizes packet efficiency; small writes may wait while earlier bytes are unacknowledged.
- **`TCP_NODELAY` enabled:** Disables Nagle on that socket so small writes flush promptly, choosing lower latency over packet coalescing.

### 25.1 What the transcript does and does not establish

The VTT states that `curl` disables Nagle, without citing a version or flag. The curl documentation confirms it: `TCP_NODELAY` is set by default (`--tcp-nodelay`; default since curl 7.50.2), and `--no-tcp-nodelay` turns it off. For hands-on proof, inspect `setsockopt(..., IPPROTO_TCP, TCP_NODELAY, ...)` in a small test program or run `strace`/`tcpdump` on your system's `curl` binary.

### 25.2 When would a backend care?

Latency-sensitive RPCs and small HTTP request/response streams often enable `TCP_NODELAY`, whereas bulk streaming workloads may prefer larger coalesced writes or `TCP_CORK`.

---

## 26. The October 2022 zero-copy proposal mentioned in the video

The lecture references an **October 2022** Linux kernel discussion proposing receive-path zero-copy — avoiding copying bytes from kernel receive memory into separate user buffers by sharing/exposing managed memory directly to the backend.

### 26.1 Conventional path vs proposed direction

```text
Conventional:
  NIC / kernel path -> Kernel socket receive buffer --[ read() COPY ]--> User-space buffer

Proposed direction:
  Kernel-managed receive data -> Shared / managed buffer region -> Application reads without payload copy
```

Even with shared buffers, buffer ownership, lifetime, pinning, synchronization, and memory pressure still must be carefully managed.

### 26.2 Historical proposal versus current Linux features

Because the transcript only describes a proposal under discussion in Oct 2022 without citing patch numbers or merge commits, do not treat that specific anecdote as a fixed shipped API. Modern Linux provides distinct zero-copy mechanisms for specific workloads — `sendfile()`, `splice()`, `MSG_ZEROCOPY`, `AF_XDP`, and `io_uring` registered/provided-buffer/ZC ops — none of which automatically eliminate all copies on every HTTPS path.

For the **receive** direction specifically, Linux has `TCP_ZEROCOPY_RECEIVE` (maps received pages into the process with `mmap()`, with strict alignment requirements) and, since Linux 6.15, `io_uring` zero-copy receive (needs NIC support).

### 26.3 How this relates to `io_uring`

Shared SQ/CQ rings avoid *syscall metadata* copies; avoiding *socket payload* copies is a separate capability governed by specific buffer registration/zero-copy operations.

---

## 27. Full lecture coverage checklist and transcript clarifications

### 27.1 Coverage checklist

- **Established connection vs actual data exchange:** Covered in Sections 1, 4, 13, 16
- **Four socket structures (SYN queue, accept queue, receive buffer, send buffer):** Covered in Section 2
- **NIC receives frame, OS parses Ethernet/IP/TCP, identifies socket:** Covered in Section 4
- **Kernel queues received data before `read()`:** Covered in Sections 4 & 5
- **TCP `ACK`, receive window (`rwnd`), and delayed `ACK`:** Covered in Section 5
- **Receive-buffer capacity & metadata overhead:** Covered in Sections 3 & 5
- **Backend must read to free buffer space:** Covered in Sections 5 & 15
- **`read()` copies kernel → user space & copy costs:** Covered in Sections 6 & 7
- **October 2022 zero-copy proposal:** Covered in Section 26
- **Raw TCP bytes vs HTTP, TLS decryption, HTTP parsing, Node & Express handlers:** Covered in Sections 11, 12, 16
- **Blocking `read()` & OS scheduler thread waking:** Covered in Sections 6 & 22
- **`select`, `poll`, `epoll`, `kqueue`, Windows `IOCP`, and `io_uring`:** Covered in Sections 8, 9, 23
- **Readiness vs completion + shared SQ/CQ rings:** Covered in Sections 8, 9, 23
- **Backend `send()` → TLS encrypt → kernel send buffer → MSS / Telnet `ls` / Nagle / `TCP_NODELAY` / `curl`:** Covered in Sections 11, 13, 14, 24, 25
- **Client `ACK`, sliding window, and backpressure:** Covered in Sections 5, 14, 15

### 27.2 Clarifications where the spoken explanation is simplified

- *(Speech-recognition cleanup: VTT "Nigel" = **Nagle**; distorted TLS/I/O terms corrected throughout.)*
- **Delayed ACK ≠ Congestion Control:** Delayed ACK batches ACKs; flow control uses `rwnd`; congestion control uses `cwnd`.
- **TCP `ACK` ≠ Request Processed:** It only confirms peer TCP receipt, not Express handler completion.
- **Kernel receives before `read()`:** Packets are buffered asynchronously before the app reads.
- **Full receive buffer ≠ blind packet drop:** TCP flow control shrinks `rwnd` to zero and slows the sender cleanly when working properly.
- **Blocked thread ≠ burning CPU:** It sleeps off-CPU until woken by data arrival, then waits for the scheduler.
- **`epoll` = readiness; `io_uring` = completion (not automatic zero-copy):** Shared SQ/CQ rings carry requests/results, not socket payload data by default.
- **TLS location varies:** Commonly user space (`OpenSSL`), unless offloaded to `kTLS`, NIC hardware, or an upstream proxy.
- **Nagle ≠ unconditional full-MSS wait:** Only holds small writes while earlier bytes remain unacknowledged.
- **`send()` return ≠ remote delivery:** Means only local kernel acceptance into send buffering.
- **Oct 2022 zero-copy = historical context; Telnet `ls` = illustrative example.**

### 27.3 Final end-to-end mental model

```text
CLIENT
  | (application writes request bytes)
  v
CLIENT TCP / TLS / HTTP implementation
  |
  v
NETWORK -> SERVER NIC -> LINUX KERNEL
  (Ethernet/IP/TCP -> identify socket -> queue bytes in Receive Buffer -> ACK + rwnd)
  |
  v
SOCKET RECEIVE BUFFER
  | read()/recv(), epoll + read(), or io_uring read
  v
BACKEND RUNTIME / TLS LIBRARY
  (decrypt TLS records -> parse HTTP framing & headers)
  |
  v
NODE HTTP SERVER (req / res) -> EXPRESS (middleware, routing) -> APPLICATION (logic / DB)
  |
  v
RESPONSE SERIALIZATION -> HTTP response -> TLS encrypt -> SOCKET SEND BUFFER -> Kernel TCP/IP -> NIC -> CLIENT
```

- **Kernel networking:** Packets, TCP sequence numbers, acknowledgements, socket state, send/receive buffering, readiness/completion interfaces.
- **Runtime & protocol libraries:** TLS record processing, HTTP parsing, request/response objects.
- **Web framework & backend code:** Middleware, routing, auth, validation, business logic, database work, and crafting the final response.
