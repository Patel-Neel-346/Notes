---
title: Backend Networking — How TCP Connections Reach a Backend
tags:
  - backend-engineering
  - networking
  - linux-kernel
  - tcp
  - sockets
  - file-descriptors
  - epoll
  - io_uring
  - syn-flood
  - cloudflare
  - performance
  - troubleshooting
type: technical-note
status: active
source:
  - Backend Networking — How TCP Connections Reach a Backend Process
  - "[[1.Async-Sync-Execution|Async & Sync Execution]]"
related:
  - "[[Backend Execution Patterns — Part 1|Execution Patterns — Part 1]]"
  - "[[1.Async-Sync-Execution|Async & Sync Execution]]"
  - "[[5-TCP-Protocol|TCP Protocol]]"
  - "[[6-TLS-Protocol|TLS Protocol]]"
  - "[[1.Many-Ways-of-HTTPS|Many Ways of HTTPS]]"
  - "[[1-Program vs Process|Program vs Process]]"
---

# 🌐 Backend Networking — How TCP Connections Reach a Backend Process

**Purpose:** Explain the complete journey of a TCP connection: from the network interface card (NIC), through Linux kernel networking, TCP handshake queues, `accept()`, file descriptors, and finally into a backend application. Covers blocking vs non-blocking I/O, `select`/`poll`/`epoll`, **`io_uring` asynchronous accept (including empty accept-queue handling and multishot)**, NAT, `conntrack`, SYN floods, SYN cookies, Cloudflare's mitigation layers, backlog tuning, performance, and troubleshooting.

- **Source:** Study notes based on the supplied backend lecture, expanded with Linux kernel I/O & runtime internals (integrated with [[1.Async-Sync-Execution|Async & Sync Execution]] and [[Backend Execution Patterns — Part 1|Part 1]]).
- **Accuracy note:** The lecture uses some helpful simplifications. This document keeps the mental model while correcting important kernel details. In particular, `listen(backlog)` on modern Linux sets the size of the **completed-connection accept queue** (and, in current kernels, also bounds the incomplete SYN request queue, see section 6.4). A file descriptor is a process-local integer handle to a kernel object, not the connection itself, and `accept()` does **not** copy the TCP connection into application memory.

---

## 📑 Contents

1. [[#1. Big picture: what happens when a client connects?|Big picture: what happens when a client connects?]]
2. [[#2. Network fundamentals: IP, ports, interfaces, and TCP|Network fundamentals: IP, ports, interfaces, and TCP]]
3. [[#3. Listening safely: `bind()`, `listen()`, and `0.0.0.0`|Listening safely: bind(), listen(), and 0.0.0.0]]
4. [[#4. The NIC and the Linux packet-receive path|The NIC and the Linux packet-receive path]]
5. [[#5. TCP three-way handshake|TCP three-way handshake]]
6. [[#6. Kernel socket structures and the two listening queues|Kernel socket structures and the two listening queues]]
7. [[#7. `accept()`: moving from a pending connection to an application FD|accept(): moving from a pending connection to an application FD]]
8. [[#8. File descriptors, sockets, and connections|File descriptors, sockets, and connections]]
9. [[#9. Blocking, non-blocking, readiness (`select`/`poll`/`epoll`), and connection I/O models|Blocking, non-blocking, readiness (select/poll/epoll), and connection I/O models]]
10. [[#10. `io_uring` and asynchronous accept (empty accept queue to multishot)|io_uring and asynchronous accept (empty accept queue to multishot)]]
11. [[#11. Backlog, queue overflow, and overload symptoms|Backlog, queue overflow, and overload symptoms]]
12. [[#12. SYN flooding and half-open connections|SYN flooding and half-open connections]]
13. [[#13. SYN cookies: how they work and their limitations|SYN cookies: how they work and their limitations]]
14. [[#14. Cloudflare's SYN-flood experience and mitigation|Cloudflare's SYN-flood experience and mitigation]]
15. [[#15. NAT, `conntrack`, firewalls, and load balancers|NAT, conntrack, firewalls, and load balancers]]
16. [[#16. Reverse proxies and why they protect origins|Reverse proxies and why they protect origins]]
17. [[#17. CPU, RSS, NAPI, DMA, and networking performance|CPU, RSS, NAPI, DMA, and networking performance]]
18. [[#18. Diagnosing a browser that keeps loading|Diagnosing a browser that keeps loading]]
19. [[#19. Practical Linux commands and what their output means|Practical Linux commands and what their output means]]
20. [[#20. Common misconceptions corrected|Common misconceptions corrected]]
21. [[#21. End-to-end diagrams and lifecycle recap|End-to-end diagrams and lifecycle recap]]
22. [[#22. Glossary|Glossary]]
23. [[#23. Knowledge-check questions|Knowledge-check questions]]
24. [[#24. References and further reading|References and further reading]]
- [[#How to study these notes|How to study these notes]]

---

## 1. Big picture: what happens when a client connects?

Suppose a browser connects to a backend server at:

```text
https://api.example.com:443
```

A simplified path is:

```text
Browser
  |
  | DNS lookup (if needed)
  v
Destination IP address
  |
  | TCP connection request
  v
Network path / router / firewall / load balancer
  |
  v
Server NIC
  |
  v
Linux kernel networking stack
  |
  v
TCP listener lookup (local address + port)
  |
  +--> SYN request state while handshake is incomplete
  |
  +--> completed connection waits in accept queue
  |
  v
Backend calls accept() or uses an async I/O mechanism (epoll / io_uring)
  |
  v
Kernel returns a new connected-socket file descriptor
  |
  v
Backend reads/writes through that descriptor
  |
  v
TLS (if HTTPS), HTTP parsing, application logic, database work
```

The key separation is:

- **Kernel responsibilities:** Packet reception, IP/TCP processing, TCP state machine, retransmissions, sequence numbers, socket buffers, connection queues, and socket resource management.
- **Application responsibilities:** Request acceptance, reading bytes, parsing protocols, authentication, business logic, database access, and writing responses.

> [!important] Core Principle
> The kernel can complete the TCP handshake **before** the backend application has called `accept()` for that connection. That distinction is central to the whole lecture.

### 1.1 Three different milestones

Do not treat these as the same event:

1. **TCP handshake completed:** The kernel's TCP state machine considers the TCP connection `ESTABLISHED`.
2. **Application accepted the connection:** `accept()` (or an equivalent asynchronous operation like `io_uring` `IORING_OP_ACCEPT`) returns a new file descriptor for the connected socket.
3. **Application request processed:** The backend has read and processed application data, such as TLS negotiation and an HTTP request.

A connection may be at **milestone 1** while sitting in the accept queue. It may be at **milestone 2** while TLS or HTTP processing has not yet happened.

---

## 2. Network fundamentals: IP, ports, interfaces, and TCP

### 2.1 IP address

An **IP address** identifies a network-layer endpoint/interface for routing packets.

Examples:

- **IPv4 loopback:** `127.0.0.1`
- **IPv6 loopback:** `::1`
- **Private IPv4 example:** `192.168.1.3`
- **Public IPv4 example:** `203.0.113.10` (documentation-only example range)

A computer may have multiple network interfaces and addresses:

- Loopback interface (`lo`)
- Ethernet interface
- Wi-Fi interface
- VPN interface
- Container or virtual-machine interfaces
- Cloud private/public interfaces

The exact list depends on the machine and its network configuration.

### 2.2 Port

A **TCP port** identifies a transport-layer endpoint on a host. A server commonly listens on a known port:

- **HTTP:** TCP `80`
- **HTTPS:** TCP `443`
- **Development API:** Often TCP `3000`, `5000`, `8000`, or `8080`

A port alone is not the whole listening identity. The local address and protocol matter too.

### 2.3 The TCP four-tuple

A TCP connection is commonly identified by this four-tuple:

```text
(source IP, source port, destination IP, destination port)
```

For example:

- **Client:** `198.51.100.25:53000`
- **Server:** `203.0.113.10:443`

The reverse direction uses the same endpoints with source and destination swapped.

The protocol (`TCP`) is also part of the broader flow identity. Two clients can connect to the same server IP and port simultaneously because their source IP/port pairs differ.

### 2.4 TCP is stateful

TCP maintains state for every connection (see [[5-TCP-Protocol|TCP Protocol]] for packet headers and state diagrams). Among other things, endpoints track:

- Initial sequence numbers (ISN) and current sequence-space state
- Acknowledgment numbers
- Receive windows and flow-control state
- Retransmission information
- Connection state (such as `SYN-SENT`, `SYN-RECEIVED`, `ESTABLISHED`, `FIN-WAIT`, and `TIME-WAIT`)
- Negotiated options where applicable (MSS, Window Scale, SACK, Timestamps)

Sequence numbers help TCP detect missing, duplicate, or out-of-order data. TCP does not simply reset a connection whenever sequence numbers are temporarily out of sync; it applies TCP's sequence and acknowledgment validation rules and retransmission/state-machine behavior.

---

## 3. Listening safely: `bind()`, `listen()`, and `0.0.0.0`

A server normally performs a sequence similar to:

```text
socket(...) -> bind(...) -> listen(...) -> accept(...)
```

### 3.1 `socket()`

Creates a socket and returns a file descriptor. For a TCP/IPv4 server, a common C call is:

```c
int listen_fd = socket(AF_INET, SOCK_STREAM, 0);
```

- `AF_INET`: IPv4 address family
- `SOCK_STREAM`: Stream socket, commonly TCP
- `0`: Choose the default protocol for the family/type combination

For IPv6, code commonly uses `AF_INET6`.

### 3.2 `bind()`

Associates the socket with a local address and port. Conceptually:

```text
bind(socket, 192.168.1.3:8080)
```

This says the socket should listen on that local address/port once placed into listening mode.

### 3.3 `listen()`

Changes a stream socket into a passive listening socket:

```c
listen(listen_fd, backlog);
```

The application is telling the kernel that it is ready to accept incoming connections. The kernel then manages TCP connection establishment and pending connections for that listener.

### 3.4 What does `0.0.0.0` mean?

`0.0.0.0` as a local bind address means **all local IPv4 interfaces** (subject to socket options and system behavior). It does not mean a special public IP address — it is a wildcard bind.

Compare:

```text
127.0.0.1:8080    # loopback only (IPv4)
192.168.1.3:8080  # a specific local IPv4 address
0.0.0.0:8080      # all local IPv4 addresses
```

For IPv6, `::` is the wildcard address. Whether an IPv6 wildcard listener also accepts IPv4-mapped connections depends on `IPV6_V6ONLY` and system configuration.

#### Security implication

If an admin-only API should be reachable only from the same machine, binding it to `127.0.0.1` is safer than binding it to `0.0.0.0`.

However, binding is only one layer of exposure control. Actual reachability also depends on:

- Host firewall rules
- Cloud security groups / network ACLs
- Routing
- NAT / port forwarding
- Container and orchestration networking
- Reverse-proxy configuration
- Authentication and authorization

A service bound to `0.0.0.0` is not automatically reachable from the entire Internet if network controls block it. Conversely, a service bound to a private interface can still be exposed to a large internal network.

> [!warning] Database Rule of Thumb
> Databases such as PostgreSQL, MySQL, MongoDB, and Elasticsearch should not be exposed directly to the public Internet unless there is a carefully designed and justified security architecture. Prefer private networking, strict firewall rules, strong authentication, TLS, and controlled access through application services or secure administrative paths.

### 3.5 Node.js example

```javascript
import http from "node:http";

const server = http.createServer((req, res) => {
  res.end("Hello");
});

// Local-machine-only example:
server.listen(8080, "127.0.0.1");

// A different deployment may intentionally bind to all IPv4 interfaces:
// server.listen(8080, "0.0.0.0");
```

Do not assume every runtime or API has identical defaults. Explicitly choose the intended bind address and verify the actual listener with `ss`.

---

## 4. The NIC and the Linux packet-receive path

The lecture describes a frame arriving at the network interface controller (NIC), then being processed by the operating system.

### 4.1 What is a NIC?

A **Network Interface Card/Controller (NIC)** is the hardware device that sends and receives network frames. It may be a physical Ethernet adapter, Wi-Fi adapter, or virtual network device.

A simplified receive path:

1. A frame arrives at the NIC.
2. The NIC checks relevant link-layer information and places received data into memory using **DMA** where supported/configured.
3. The NIC notifies the CPU, commonly through interrupts, or the driver polls for work.
4. The Linux driver and networking stack process the received packet.
5. Ethernet, IP, and TCP processing identify the packet's destination and connection/listener.
6. TCP state and socket queues are updated as appropriate.

*This is a conceptual path. Real Linux networking includes driver-specific behavior, offloads, virtual devices, bridges, VLANs, tunnels, XDP, Netfilter, and other hooks.*

### 4.2 DMA: Direct Memory Access

**DMA** allows a device to transfer packet data to/from system memory without the CPU copying every byte itself.

The CPU still performs setup, bookkeeping, packet processing, and application work. DMA does not mean the CPU is uninvolved.

### 4.3 Interrupts and NAPI

A NIC can notify the CPU with interrupts when packets arrive. Handling every packet with a separate interrupt can become expensive at high packet rates.

Linux uses **NAPI** (originally "New API"; today the name is just a name) to combine interrupt notification with polling/batched packet processing:

1. An interrupt signals that work has arrived.
2. The driver schedules NAPI processing.
3. The kernel polls a batch of packets.
4. Once the work is drained, interrupt-driven notification can resume.

This reduces interrupt overhead under load.

### 4.4 RSS: Receive Side Scaling

**RSS** can distribute incoming flows across multiple hardware receive queues and CPUs. Hashing commonly uses network/transport header information so packets belonging to a flow can be steered consistently.

Why this matters:

- A single CPU should not necessarily process every packet on a high-throughput server.
- Multiple receive queues can improve parallelism.
- Poor queue/CPU/NUMA placement can reduce performance.

### 4.5 Offloads and smart NICs

NICs may support offloads such as checksum calculation, segmentation (`TSO`), or receive coalescing (`LRO`). The kernel has software counterparts of the last two, `GSO` (segmentation) and `GRO` (coalescing). Some advanced devices can perform additional programmable packet processing.

The lecture mentions **smart NICs** and moving work closer to the network card. This is a real design direction, but exact capabilities depend on the NIC, driver, firmware, kernel, and deployment.

> [!note] Important distinction
> A NIC generally receives the Ethernet frame and participates in hardware offloads. The normal Linux IP/TCP stack still performs much of the protocol processing unless a specific offload or accelerated path changes it.

---

## 5. TCP three-way handshake

TCP uses a three-way handshake to establish synchronized connection state.

### 5.1 The three messages

```mermaid
sequenceDiagram
  participant C as Client
  participant S as Server kernel
  C->>S: SYN (client initial sequence number x)
  S->>C: SYN-ACK (server ISN y + ACK x+1)
  C->>S: ACK (acknowledges server ISN y+1)
  Note over C,S: TCP connection established
```

- **Step 1 — `SYN`:** The client sends a TCP segment with the `SYN` flag set. It proposes its initial sequence number (ISN) `x` and may include TCP options (MSS, Window Scale, SACK).
- **Step 2 — `SYN-ACK`:** The server TCP stack responds with `SYN` (its own ISN `y`) and `ACK` acknowledging the client's SYN sequence space (`x + 1`, because `SYN` consumes one sequence number).
- **Step 3 — `ACK`:** The client acknowledges the server's `SYN` with `y + 1`. The handshake is now complete from TCP's perspective.

### 5.2 Why three messages?

Both sides need to:

- Exchange initial sequence numbers
- Confirm that each side can receive packets from the other
- Establish the initial state needed for reliable, ordered byte-stream communication

TCP is **full duplex**: both sides can send and receive data simultaneously.

### 5.3 TCP is not HTTP

TCP establishment happens **before** application protocols such as HTTP/1.1 or HTTP/2 are used over that connection.

For HTTPS, **TLS negotiation** is also required before encrypted HTTP application data can be exchanged (with details depending on protocol/version and connection reuse — see [[1.Many-Ways-of-HTTPS|Many Ways of HTTPS]] and [[6-TLS-Protocol|TLS Protocol]]).

A successful TCP handshake does **not** prove that the application is healthy.

---

## 6. Kernel socket structures and the two listening queues

When a server listens, the kernel maintains state associated with the listening socket. For TCP, **two logical queues** are especially important.

![TCP Connection Establishment — SYN Queue, Accept Queue, and accept()](images/tcp-connection-queues.png)
*Figure 1: Lecture diagram showing client `SYN -> SYN/ACK -> ACK` traversing the SYN Queue into the Accept Queue before the backend process (`PID`) consumes it via `accept()`. (Note: "copy" on the whiteboard is conceptual shorthand — in reality `accept()` returns a new FD handle referencing the kernel-managed socket rather than copying TCP connection state into user memory.)*

### 6.1 The SYN / request queue

This holds requests for connections whose TCP handshake is not yet complete (often called **incomplete** or **half-open** connection requests).

When a `SYN` arrives:

1. The kernel identifies the matching listener.
2. It creates/maintains request state for the handshake, subject to implementation and SYN-cookie behavior.
3. It sends `SYN-ACK`.
4. It waits for the final `ACK`.

This is often called the **SYN queue**, though kernel implementation details are more nuanced than a simple textbook FIFO queue.

### 6.2 The accept queue

After the final `ACK` is accepted and the TCP connection is established, the connection becomes eligible to be accepted by the application.

It waits in the completed-connection queue, commonly called the **accept queue**.

The application retrieves connections from this queue by calling `accept()` / `accept4()` or by submitting an asynchronous accept operation (such as `io_uring` `IORING_OP_ACCEPT`).

### 6.3 Lifecycle diagram

```mermaid
flowchart TD
  A["Client sends SYN"] --> B["Kernel finds listening socket"]
  B --> C["Create/maintain SYN request state (SYN queue or SYN cookie)"]
  C --> D["Kernel sends SYN-ACK"]
  D --> E{"Final ACK received and valid?"}
  E -->|"No"| F["Request remains pending (retransmit/timeout)"]
  E -->|"Yes"| G["TCP connection established"]
  G --> H["Completed connection enters Accept Queue"]
  H --> I{"Application accepts it?"}
  I -->|"No"| H
  I -->|"Yes"| J["Kernel creates & returns new connected-socket FD"]
  J --> K["Application reads/writes connection via FD"]
```

### 6.4 Important Linux backlog correction

On modern Linux, the `backlog` argument to `listen()` controls the **maximum length of the queue of fully established sockets waiting to be accepted**.

The incomplete SYN request queue has its own setting:

```bash
sysctl net.ipv4.tcp_max_syn_backlog
```

However, do not think of the two queues as fully independent. The `listen(2)` man page and the kernel documentation describe `tcp_max_syn_backlog` as the limit for incomplete requests, but the current kernel code (`tcp_conn_request()`, checked in Linux 6.12) does this when a `SYN` arrives:

- If the number of pending requests for this listener has reached the listen backlog (after the `somaxconn` cap), the request queue counts as **full**: the kernel uses a SYN cookie, or drops the `SYN` if cookies are disabled.
- If the **accept queue** is already full, the `SYN` is dropped.
- `tcp_max_syn_backlog` is applied mainly when SYN cookies are disabled: the last quarter of it is kept for clients the kernel already knows to be real.

So raising `tcp_max_syn_backlog` alone does not make the SYN queue bigger if the listen backlog or `somaxconn` is small.

The backlog is capped by:

```bash
sysctl net.core.somaxconn
```

If the application requests a `backlog` larger than `somaxconn`, Linux silently caps it to `somaxconn`.

The exact defaults are kernel-version dependent. On Linux 5.4 and later, the documented default `somaxconn` is `4096`; older kernels commonly used `128`. Always inspect the running system rather than memorizing a default.

> [!note] SYN Cookies Caveat
> SYN cookies alter how incomplete requests are handled and make the simple "every SYN occupies a normal queue entry" model incomplete.

---

## 7. `accept()`: moving from a pending connection to an application FD

This is one of the most important sections.

### 7.1 The listening descriptor and connected descriptor are different

A server creates a listening socket and gets a descriptor:

```text
listen_fd = 3
```

It calls `listen()` on that descriptor. When a client connection is ready, the server calls:

```c
int client_fd = accept(listen_fd, ...);
```

On success, `accept()` returns a **new file descriptor** for the connected socket:

```text
FD 3 -> listening socket (continues accepting new clients)
FD 4 -> connected socket for Client A
FD 5 -> connected socket for Client B
FD 6 -> connected socket for Client C
```

The listening FD remains open. It is **not** consumed by accepting one client.

### 7.2 What happens inside `accept()`?

Conceptually:

1. The process enters the kernel through the `accept()` system call.
2. The kernel checks the listening socket's completed-connection accept queue.
3. If a connection is available, the kernel removes one from the queue.
4. The kernel creates/installs a new descriptor in the calling process's file descriptor table, referring to the accepted connected socket.
5. The system call returns that integer descriptor to userspace.

The connected socket's TCP state and buffers remain **kernel-managed**. The kernel does **not** copy the entire TCP connection into the application's private memory. The application receives a handle it can use for operations such as `read()`, `recv()`, `write()`, `send()`, `getsockopt()`, and `close()`.

### 7.3 What if the accept queue is empty? (Comparing all 3 models)

When the backend tries to accept a client and **no established connection is sitting in the accept queue yet**, what happens next completely depends on the I/O model your backend uses:

1. **Blocking listening socket (`accept()`):**
   - `accept()` puts the calling thread into an interruptible kernel sleep (`TASK_INTERRUPTIBLE`) on the listening socket's wait queue (`sk_wq`).
   - The thread is **not** burning CPU cycles in a loop while asleep.
   - The instant a remote client completes the 3-way handshake and enters the accept queue, the kernel wakes the sleeping thread and `accept()` returns the new `client_fd`.
   - *Limitation:* That thread is stuck waiting only for new connections on `listen_fd` and cannot serve existing clients while asleep unless you dedicate separate threads.

2. **Non-blocking listening socket (`O_NONBLOCK` / `SOCK_NONBLOCK`) + Readiness (`epoll`):**
   - Calling `accept()` on an empty accept queue does **not** sleep. It immediately returns `-1` and sets `errno` to `EAGAIN` or `EWOULDBLOCK`.
   - The event loop registers `listen_fd` with `epoll_ctl(EPOLL_CTL_ADD, listen_fd, EPOLLIN)` and goes to sleep in `epoll_wait()` alongside all existing connected sockets.
   - When a client completes the 3-way handshake and lands in the accept queue, the kernel marks `listen_fd` as readable (`EPOLLIN`), waking `epoll_wait()`.
   - The application then loops `accept4(..., SOCK_NONBLOCK | SOCK_CLOEXEC)` to drain ready connections until it hits `EAGAIN` again.

3. **Asynchronous completion with `io_uring` (`IORING_OP_ACCEPT`):**
   - Instead of calling `accept()` synchronously or waiting for `EPOLLIN` readiness and *then* calling `accept()`, the application writes an `IORING_OP_ACCEPT` request (SQE) into the shared **Submission Queue** and notifies the kernel (`io_uring_enter()` or `SQPOLL`).
   - **If the accept queue is non-empty:** The kernel pops the socket immediately and places a CQE (`res = client_fd`) onto the **Completion Queue**.
   - **If the accept queue is empty:** Your backend thread **neither blocks inside `accept()` nor receives `EAGAIN` to retry manually**. Instead, the kernel **arms an internal poll handler on `listen_fd`'s wait queue (`sk_wq`)** and returns your thread immediately to do other work! Later, when a new client's final `ACK` promotes a socket into the accept queue, the wake callback schedules the accept to be retried (as task work of the submitting thread), which installs `client_fd` into your FD table and posts the CQE (`res = client_fd`) to the Completion Queue.
   - *(Full breakdown & multishot flow in [[#10. `io_uring` and asynchronous accept (empty accept queue to multishot)|Section 10]]).*

### 7.4 C example

```c
int listen_fd = socket(AF_INET, SOCK_STREAM, 0);
/* Configure address, then bind(). */
bind(listen_fd, (struct sockaddr *)&addr, sizeof(addr));
listen(listen_fd, 512);

for (;;) {
    int client_fd = accept(listen_fd, NULL, NULL);
    if (client_fd < 0) {
        /* Handle EINTR, EAGAIN/EWOULDBLOCK, or another error. */
        continue;
    }

    /* client_fd is a NEW descriptor for this connected client. */
    handle_client(client_fd);
}
```

*This is only a teaching example. A production server must handle errors carefully, configure non-blocking behavior where appropriate, manage client lifetimes, and avoid doing long-running work in a way that blocks its accept loop.*

### 7.5 `accept4()`

Linux provides `accept4()`, which can set flags atomically at accept time, commonly:

- `SOCK_NONBLOCK`
- `SOCK_CLOEXEC`

This avoids separate `fcntl()` syscalls for every newly accepted connection.

---

## 8. File descriptors, sockets, and connections

### 8.1 What is a file descriptor?

On Unix-like systems, a **file descriptor (FD)** is a small non-negative integer used by a process to refer to an open kernel resource.

Examples include:

- Regular files
- Sockets
- Pipes
- Terminals
- Devices
- Event descriptors such as `eventfd` and `epoll` instances

The descriptor is an entry in a process's descriptor table. It points to a kernel **open file description** (an entry in the system-wide open file table), which in turn refers to the socket object or inode.

### 8.2 A file descriptor is not the resource itself

Think of it as a handle or reference:

```text
Backend process FD Table      Kernel Open File / Socket Objects
┌─────────────────────────┐   ┌───────────────────────────────────┐
│ FD 0 ───────────────────┼──▶│ standard input (/dev/stdin)       │
│ FD 1 ───────────────────┼──▶│ standard output (/dev/stdout)     │
│ FD 2 ───────────────────┼──▶│ standard error (/dev/stderr)      │
│ FD 3 ───────────────────┼──▶│ listening socket (port 8080)      │
│ FD 4 ───────────────────┼──▶│ connected socket (Client A)       │
│ FD 5 ───────────────────┼──▶│ connected socket (Client B)       │
└─────────────────────────┘   └───────────────────────────────────┘
```

The integer `4` is not the TCP connection data. It is a **process-local handle** that lets the process ask the kernel to operate on the socket. Another process can have its own `FD 4` referring to a completely different resource (and threads inside the *same* process share the same FD table!).

> [!warning] FD Exhaustion (`EMFILE: too many open files`)
> `open()` / `accept()` allocates the lowest free FD integer; `close()` frees it for reuse. If a backend leaks sockets without closing them — or hits its process descriptor cap (`ulimit -n`, often `1024–65536` depending on OS config) — `accept()` fails with `EMFILE` even when RAM and CPU have plenty of headroom. Check live FD count with `ls -l /proc/<PID>/fd | wc -l`.

### 8.3 Listening socket versus connected socket

- A **listening socket** is a passive endpoint waiting for incoming connection requests.
- A **connected socket** represents one established TCP connection.

One listening socket can accept many connected sockets:

```text
Listening socket FD 3
  ├── Connected socket FD 4: Client A
  ├── Connected socket FD 5: Client B
  ├── Connected socket FD 6: Client C
  └── Connected socket FD 7: Client D
```

The listening socket is not literally a wall-mounted electrical socket, but that analogy can help: one listening endpoint can produce many individual connected endpoints.

### 8.4 Closing a descriptor

`close(fd)` releases that descriptor reference. For a socket, when the final relevant reference is closed, the kernel performs socket teardown according to TCP state and shutdown semantics.

Closing one duplicated descriptor does not necessarily destroy the underlying socket if another descriptor (or forked child process) still refers to the same open resource.

TCP close can involve `FIN` exchange, half-close behavior, `TIME_WAIT`, resets (`RST`), and other state transitions.

---

## 9. Blocking, non-blocking, readiness (`select`/`poll`/`epoll`), and connection I/O models

When backends accept and read from sockets, it is essential not to conflate **synchronous vs asynchronous APIs** with **blocking vs non-blocking system calls** (expanded from [[1.Async-Sync-Execution|Async & Sync Execution]]):

- **Synchronous execution:** Caller waits for the called operation to finish before proceeding.
- **Asynchronous execution:** Programming interface model — caller can suspend the current task (`Promise` / callback) and continue other work while the operation is pending.
- **Blocking I/O:** Syscall behavior — calling thread is prevented from making progress (`TASK_INTERRUPTIBLE` sleep) until the syscall returns.
- **Non-blocking I/O:** Syscall behavior — calling thread receives an immediate return, failing with `errno = EAGAIN`/`EWOULDBLOCK` if it cannot proceed right now.

> [!important] Crucial Distinction (Node.js / libuv Example)
> A libuv worker thread may perform a **blocking** `read()` syscall inside the kernel for `fs.promises.readFile()`, yet the JavaScript main thread stays free — so the JS API is still **asynchronous**! Meanwhile, TCP/HTTP network sockets in Node.js do **not** consume libuv thread-pool workers (`UV_THREADPOOL_SIZE`, default 4, max 1024): they use **non-blocking sockets (`O_NONBLOCK`) + `epoll` readiness** directly on Linux (or `kqueue` on macOS, `IOCP` on Windows).

### 9.1 Blocking I/O

A blocking operation waits until it can make progress or an error occurs.

- Example: a blocking `accept()` with no pending connection makes the calling thread sleep. Similarly, a blocking `read()` waits until data arrives.
- Blocking does not automatically mean bad performance. It can be simple and effective for workloads with a modest number of connections or a thread-per-connection design where resource usage is acceptable.

### 9.2 Non-blocking I/O (`O_NONBLOCK`)

A non-blocking socket does not wait for the operation to become possible:

```c
// Set a socket to non-blocking mode
int flags = fcntl(sockfd, F_GETFL, 0);
fcntl(sockfd, F_SETFL, flags | O_NONBLOCK);
```

When you call `accept()` or `read()` on an empty non-blocking socket, the syscall returns `-1` immediately with `errno = EAGAIN` (or `EWOULDBLOCK`, equivalent on Linux).

The application needs a **readiness notification mechanism** (`select`, `poll`, `epoll`, `kqueue`) or a **completion mechanism** (`io_uring`, Windows `IOCP`) to know when to proceed.

### 9.3 Readiness versus completion

- **Readiness API (`select`, `poll`, `epoll`):** Tells the application that a file descriptor *should not block* right now (e.g., `listen_fd` has connections ready for `accept()`, or `client_fd` is readable/writable). The application still executes `accept()`, `read()`, or `write()` itself.
- **Completion API (`io_uring` on Linux, `IOCP` on Windows):** The application submits the *actual operation* (`IORING_OP_ACCEPT`, `IORING_OP_READ`, `IORING_OP_WRITE`) to the kernel and later harvests the finished result.

### 9.4 `select()`, `poll()`, and `epoll` compared

Linux evolved three generations of readiness-monitoring syscalls for watching many file descriptors:

- **`select()`:**
  - *Model:* Readiness via fixed-size FD bit-sets (`fd_set`).
  - *Scalability:* Limited by compile-time `FD_SETSIZE` (typically `1024` descriptors). Caller must rebuild the bit-sets before every call, and the kernel performs an $O(n)$ linear scan over all descriptors.
  - *Regular files:* Generally reports regular files as ready immediately.
- **`poll()`:**
  - *Model:* Readiness via dynamically sized `pollfd` array.
  - *Scalability:* Removes the `1024` `FD_SETSIZE` cap, but the kernel **still** performs an $O(n)$ linear scan across all supplied descriptors on every call.
  - *Regular files:* Generally reports regular files as ready immediately.
- **`epoll`:**
  - *Model:* Readiness with a **persistent kernel interest list** (red-black tree) and a separate **ready list** (doubly linked list).
  - *Scalability:* `epoll_wait()` returns only active/ready descriptors ($O(k)$ where $k \ll n$), scaling cleanly to tens of thousands of idle keep-alive sockets without scanning all $n$ sockets on each tick. Linux-specific; modifying the interest list uses `epoll_ctl()`. (Colloquially called "$O(1)$", though real throughput still scales with $k$ ready events and `epoll_ctl` churn.)
  - *Regular files:* **Cannot normally monitor regular disk files** — `epoll_ctl()` fails with `EPERM`! (That is why runtimes like libuv use a worker thread pool for file I/O while using `epoll` for network sockets.)

### 9.5 How `epoll` works in an event loop

A typical event-loop pattern:

1. Create an epoll instance with `epoll_create1()`.
2. Register sockets using `epoll_ctl(EPOLL_CTL_ADD, ...)`.
3. Wait for events using `epoll_wait(..., timeout)` (Note: runtimes like Node.js/libuv manage timers in a user-space min-heap and pass the shortest remaining timer duration as `epoll_wait`'s timeout so timers fire on schedule).
4. When a socket is readable/writable, perform non-blocking I/O (`accept4`, `read`, `write`).
5. Handle `EAGAIN`, partial reads/writes, errors, and hangups.
6. Continue waiting for more events.

```mermaid
flowchart LR
  Loop["Backend Event Loop (epoll_wait)"] -->|"Listen FD readable (EPOLLIN)"| Accept["Loop accept4() until EAGAIN"]
  Loop -->|"Client A readable (EPOLLIN)"| Read["recv() / read() Client A until EAGAIN"]
  Loop -->|"Client B writable (EPOLLOUT)"| Write["send() / write() Client B"]
```

A readable listening socket means **one or more** connection requests may be ready to accept. The server should normally call `accept()`/`accept4()` in a loop until it reaches `EAGAIN` when using a non-blocking listener.

> [!important] `EPOLLIN` ≠ Complete Application Message
> `EPOLLIN` only says that a `read()` is not expected to block (some bytes, EOF, or an error are available). Spurious wake-ups are possible, so still use non-blocking sockets and handle `EAGAIN`. It does **not** mean a full HTTP request or database payload has arrived; your parser must handle partial frames across multiple `epoll_wait()` cycles.

### 9.6 Level-triggered vs Edge-triggered `epoll`

- **Level-triggered (LT, default):** Readiness remains reported on subsequent `epoll_wait()` calls for as long as the accept queue has pending connections or the receive buffer still has unread bytes. Safer and easier to use.
- **Edge-triggered (`EPOLLET`):** Notification is given when something changes (e.g., new data or a new connection arrives), not for as long as data remains. The application **must** drain all pending connections (`accept()`) or bytes (`read()`) until `EAGAIN`; otherwise, leftover items in the queue won't re-trigger `epoll_wait()` and the socket will stall.

### 9.7 The C10K problem

**C10K** refers to the engineering challenge of handling around 10,000 concurrent connections efficiently on a single server.

The challenge is not simply "can the kernel store 10,000 sockets?" It is managing them without excessive:

- Threads and thread stacks
- Context switching
- Memory use
- System calls
- Polling overhead ($O(n)$ scans in `select`/`poll`)
- CPU work
- Per-connection application state

One process can manage thousands of connections because a connection does not require one process or one thread. An event loop (`epoll` / `kqueue` / `io_uring`) can coordinate many sockets. However, the application still needs enough memory, CPU, descriptors, buffers, and scheduling capacity.

### 9.8 Connection count is not request throughput

A server can have many idle keep-alive connections while processing relatively few requests per second. Conversely, a smaller number of connections can carry a very high request rate.

Keep these metrics separate:

- Concurrent connections
- Requests per second
- Bytes per second
- Packets per second
- CPU work per request
- Latency and queueing

---

## 10. `io_uring` and asynchronous accept (empty accept queue to multishot)

The lecture notes that `accept()` can block when the accept queue is empty and connects this to Linux **`io_uring`**.

### 10.1 What is `io_uring`?

Introduced in Linux 5.1 (2019; `IORING_OP_ACCEPT` came in 5.5 and `IORING_OP_READ`/`RECV` in 5.6), **`io_uring`** is a Linux asynchronous I/O interface built around **two lockless ring buffers** shared directly in memory between user space and the kernel:

1. **Submission Queue (SQ):** Contains **Submission Queue Entries (SQEs)** — 64 bytes each, specifying opcode (e.g., `IORING_OP_ACCEPT`, `IORING_OP_READ`, `IORING_OP_WRITE`, `IORING_OP_TIMEOUT`), file descriptor, buffer/flags, and a 64-bit **`user_data`** tag so your app can match completions in $O(1)$ time.
2. **Completion Queue (CQ):** Contains **Completion Queue Entries (CQEs)** — 16 bytes each, returning **`user_data`**, **`res`** (the accepted `client_fd`, bytes transferred, or negative `-errno`), and **`flags`** (e.g., `IORING_CQE_F_MORE`).

```mermaid
flowchart LR
  subgraph UserSpace["User Space"]
    APP["Backend App"]
    SQ["Submission Queue (SQ): 64-byte SQEs (IORING_OP_ACCEPT, user_data)"]
    CQ["Completion Queue (CQ): 16-byte CQEs (res = new client_fd, flags)"]
  end
  subgraph Kernel["Linux Kernel"]
    CTX["io_uring Context / Syscall or SQPOLL"]
    WQ["Listening Socket Accept Queue & Wait Queue (sk_wq)"]
    WQE["io-wq Worker Threads (for blocking ops)"]
  end

  APP -->|"writes SQE, updates tail"| SQ
  SQ -->|"io_uring_enter() or SQPOLL"| CTX
  CTX -->|"checks accept queue / arms async poll if empty"| WQ
  CTX -->|"offloads if VFS/blocking needed"| WQE
  WQ -->|"connection completes handshake -> posts CQE"| CQ
  WQE -->|"posts CQE"| CQ
  CQ -->|"reaps CQE, correlates user_data"| APP
```

#### Three `io_uring` execution modes

- **Interrupt-driven (default):** User space batches 1 or more SQEs and calls `io_uring_enter()`; the kernel runs non-blocking fast paths immediately or arms async callbacks. Devices and sockets signal that they are ready through the normal interrupt-driven paths, and the kernel then posts the CQEs.
- **`IOPOLL` (`IORING_SETUP_IOPOLL`):** Busy-polling completion mode for supported NVMe storage with `O_DIRECT` (bypasses hardware interrupt overhead for ultra-low-latency storage).
- **`SQPOLL` (`IORING_SETUP_SQPOLL`):** A dedicated kernel thread (named `iou-sqp-<pid>`) polls the Submission Queue — meaning user space can submit new I/O operations **without executing a syscall**. After being idle for `sq_thread_idle` the thread sleeps, and the application must wake it with `io_uring_enter()`.

### 10.2 Deep dive: What happens when `accept` runs on an EMPTY accept queue in `io_uring`?

Compare what happens the moment the backend wants to accept a connection when **no connection is waiting in the accept queue**:

- **In blocking `accept()`:** Your thread sleeps inside the syscall (`TASK_INTERRUPTIBLE`), blocked until a client arrives.
- **In non-blocking `accept()` + `epoll`:** `accept()` immediately fails with `EAGAIN`. You wait in `epoll_wait()` for `EPOLLIN`, then wake up and make *another* `accept()` syscall to actually grab the FD.
- **In `io_uring` (`IORING_OP_ACCEPT`):**
  1. Your backend writes an `IORING_OP_ACCEPT` SQE targeting `listen_fd` into the SQ ring and calls `io_uring_enter()` (or relies on `SQPOLL`).
  2. Inside the kernel, `io_accept()` inspects `listen_fd`'s accept queue:
     - **Fast path (Accept queue is NOT empty):** The kernel pops the established socket immediately, allocates `client_fd` in your process FD table, and posts a CQE right into the CQ ring with `res = client_fd` — zero extra wait!
     - **Async path (Accept queue IS empty):** Rather than failing with `-EAGAIN` to userspace or parking your thread inside `accept()`, the kernel **arms an internal poll handler (`io_arm_poll_handler`) on `listen_fd`'s wait queue (`sk_wq`)** (this "fast poll" exists since Linux 5.7) and **returns immediately to userspace**! Your event loop thread stays 100% free to handle reads, writes, timers, or HTTP parsing for existing clients.
  3. Later, a new client sends `SYN` → kernel sends `SYN-ACK` → client replies `ACK`. As soon as the TCP stack moves that established connection into `listen_fd`'s accept queue, the socket wakes its wait queue (`sk_wq`), firing `io_uring`'s registered callback (`io_poll_wake`), which queues task work for the submitting thread.
  4. When that task work runs, the accept is retried: the kernel pops the newly established socket from the accept queue, installs the new `client_fd` into the process FD table, and writes the CQE (`res = client_fd`) into the **Completion Queue** — ready for your backend to reap cleanly!

*(Note: Internally, for operations that would truly block in the VFS layer—such as buffered disk reads—`io_uring` offloads them to its internal kernel worker threads (`io-wq`, visible as `iou-wrk-*`). For `IORING_OP_ACCEPT` on TCP sockets, Linux uses non-blocking fast-path + kernel socket wait-queue polling.)*

### 10.3 Ordinary one-shot accept

A normal `IORING_OP_ACCEPT` request completes **once** (either immediately if the accept queue has a socket, or via the internal `sk_wq` callback once the next client completes its 3-way handshake). To accept another connection afterward, the application submits a fresh accept SQE.

### 10.4 Multishot accept (`IORING_ACCEPT_MULTISHOT`)

Linux `io_uring` supports **multishot accept** on supported kernels (documented as available since **Linux 5.19** via `io_uring_prep_multishot_accept`).

With multishot accept:

- **One** submitted accept SQE stays persistently armed in the kernel on `listen_fd` and can produce **multiple** CQE completion events over time — whether connections arrive immediately or trickle in later from an empty accept queue.
- Each incoming completed handshake produces a new CQE containing the newly accepted descriptor in `cqe->res`.
- The application checks **`IORING_CQE_F_MORE`** in `cqe->flags`:
  - If `IORING_CQE_F_MORE` is set, the multishot request remains active and will keep delivering future connections automatically with **zero extra `accept()` or `io_uring_enter()` submission syscalls**.
  - If `IORING_CQE_F_MORE` is absent (for instance, due to an error or CQ overflow), the request has terminated and must be resubmitted.

```mermaid
sequenceDiagram
  participant App as Application
  participant SQ as Submission Queue
  participant K as Kernel (listen_fd Accept Queue)
  participant CQ as Completion Queue

  App->>SQ: Submit 1 multishot accept SQE
  SQ->>K: Arm persistent accept on listen_fd
  Note over K: Accept queue empty - kernel arms wait queue (thread stays free)
  K-->>CQ: CQE 1 - accepted FD 20 + IORING_CQE_F_MORE
  K-->>CQ: CQE 2 - accepted FD 21 + IORING_CQE_F_MORE
  K-->>CQ: CQE 3 - accepted FD 22 + IORING_CQE_F_MORE
  CQ->>App: Reap completions (no extra accept syscalls needed)
```

Multishot accept eliminates both `epoll_wait` readiness round-trips and repeated submission overhead for servers accepting bursts of TCP connections.

### 10.5 Important: `io_uring` does not make an application automatically asynchronous

The application (or runtime) must explicitly use the `io_uring` interface, manage SQEs/CQEs, handle errors, track operation state via `user_data`, and manage accepted descriptors. It is not a magic switch that turns synchronous user code into async behavior.

### 10.6 Does Node.js use `io_uring` for `accept()`? (Plus PostgreSQL 18 real-world example)

- **Node.js & `libuv`:** Do not assume that a Node.js application automatically uses `io_uring` for TCP `accept()` or `fs.promises.readFile()`. On Linux, `libuv`'s network sockets (`net`, `http`, database TCP sockets) use **`epoll` readiness**, while blocking file/crypto/DNS operations use **libuv's thread pool** (`UV_THREADPOOL_SIZE`). Newer libuv versions can use `io_uring` internally for some things (such as batching `epoll_ctl` calls, or optionally some file operations), but socket readiness still comes from `epoll`. Standard JS APIs (`Promise`, `async`/`await`) are user-space abstractions managed by V8/libuv, not raw `io_uring` bindings. Verify the exact Node.js/libuv version and configuration before making performance claims.
- **PostgreSQL 18 AIO:** Unlike Node.js, **PostgreSQL 18** introduced a dedicated Asynchronous I/O (AIO) subsystem (`io_method = 'worker' | 'io_uring' | 'sync'`, default `worker`) that explicitly supports native Linux `io_uring` for table scans, bitmap heap scans, and vacuum operations.

---

## 11. Backlog, queue overflow, and overload symptoms

### 11.1 What does `backlog` mean?

The `listen(fd, backlog)` argument specifies the requested maximum length of the **completed-connection accept queue** on modern Linux.

- It is **not** a universal "maximum number of all connections the server can ever handle."
- The actual value is capped by `net.core.somaxconn`.
- The incomplete handshake request queue (SYN queue) is also bounded by this backlog in current kernels, and `net.ipv4.tcp_max_syn_backlog` is an additional control (see section 6.4).

### 11.2 What if the accept queue fills?

If the application is not calling `accept()` quickly enough:

1. Connections complete their 3-way handshake.
2. The accept queue fills up to `min(backlog, somaxconn)`.
3. New completed connections cannot be queued successfully.
4. New `SYN`s are dropped while the accept queue is full. For a handshake that was already in progress, the kernel by default ignores the final `ACK` and retransmits its `SYN-ACK` later (the client already believes it is connected); with `tcp_abort_on_overflow=1` it sends a reset (`RST`).
5. Clients experience delays, retransmissions, connection failures, or timeouts.

*The exact packet-level behavior depends on kernel state and configuration. Do not assume every overflow always produces one identical packet sequence.*

### 11.3 Why might the application accept too slowly?

Possible reasons:

- The event loop is blocked by synchronous CPU work.
- The process is CPU-starved.
- The application is paused by garbage collection (GC).
- The accept loop performs expensive work before looping back to accept the next connection.
- There are too few workers or event-loop threads for the load.
- The process hit an FD limit (`EMFILE`).
- Memory pressure or socket-buffer pressure exists.
- The host is overloaded by other services.

A **reverse proxy** often accepts client connections at the edge and manages upstream connections separately, which can isolate the application from some connection-management pressure. It does not eliminate overload; it moves and manages parts of the work.

### 11.4 Increasing backlog is not a complete fix

A larger queue can absorb a traffic burst for a longer period. It does **not** make the backend process connections faster.

If arrival rate remains higher than service/accept rate, the queue eventually fills regardless of its size — and a larger queue can increase memory usage and queueing latency. Tune based on measurements, not by blindly setting the largest possible value.

### 11.5 Useful settings

```bash
# Completed connection accept queue cap
sysctl net.core.somaxconn

# Incomplete SYN request queue tuning
sysctl net.ipv4.tcp_max_syn_backlog

# SYN cookie behavior
sysctl net.ipv4.tcp_syncookies

# Behavior when an accept queue overflows
sysctl net.ipv4.tcp_abort_on_overflow
```

`tcp_abort_on_overflow` changes how Linux responds (send `RST` vs drop `ACK`) when a listening service cannot accept connections quickly enough. Changing it is a deliberate operational decision, not a generic performance fix.

---

## 12. SYN flooding and half-open connections

### 12.1 What is a SYN flood?

A **SYN flood** is a denial-of-service (DoS) attack that sends many TCP `SYN` requests and attempts to exhaust resources associated with processing new connection attempts.

In the **normal handshake**:

```mermaid
sequenceDiagram
  participant C as Client
  participant S as Server
  C->>S: SYN
  S->>C: SYN-ACK
  C->>S: ACK
  Note over C,S: Connection established
```

In an **incomplete handshake**:

```mermaid
sequenceDiagram
  participant A as Attacker or Unreachable Source
  participant S as Server
  A->>S: SYN
  S->>A: SYN-ACK
  Note over A,S: Final ACK never arrives - Server retains request state until timeout or mitigation
```

A large number of incomplete handshakes can consume request-state capacity and processing resources.

### 12.2 Spoofed source addresses

An attacker may forge source IP addresses (**IP spoofing**), subject to network controls and the ability to send packets with forged source addresses.

The server sends `SYN-ACK` replies to the forged addresses. If the real owners did not initiate the connection, they generally do not return the expected final `ACK` (often dropping it or ignoring unsolicited `SYN-ACK` packets). This can leave many incomplete handshakes sitting in the SYN request queue.

Source-address validation (`BCP 38`) and anti-spoofing practices in networks can reduce some spoofed traffic, but they do not eliminate all SYN floods.

### 12.3 Attack categories

- **Spoofed-source SYN flood:** Uses forged source addresses.
- **Non-spoofed / direct SYN flood:** Uses reachable source addresses (often dropping outbound `SYN-ACK` locally via firewall) and does not complete handshakes.
- **Distributed SYN flood:** Many source systems or botnet nodes generate attack traffic simultaneously.

The attacker does not need to exhaust only the SYN queue. High packet rates can also consume bandwidth, CPU, NIC queues, firewall state, `conntrack` entries, and outbound response capacity.

### 12.4 Why is this a DoS?

The goal is to reduce availability for legitimate users, not necessarily to compromise data. Symptoms may include:

- New connections time out or fail.
- SYN-related counters increase rapidly.
- Packet rates become unusually high.
- CPU or NIC processing becomes saturated.
- Firewall / `conntrack` tables approach limits.
- Legitimate traffic is delayed or dropped.

---

## 13. SYN cookies: how they work and their limitations

### 13.1 The normal approach

In a normal TCP handshake, after receiving a `SYN`, the server usually allocates request state (`request_sock`) while waiting for the final `ACK`. This state consumes memory and queue slots.

### 13.2 The SYN-cookie idea

A **SYN cookie** allows the server to avoid allocating ordinary per-request SYN state for each incomplete handshake:

1. Client sends `SYN`.
2. Server computes a cookie using connection 4-tuple, a secret key, a time counter, and encoded TCP-option information (like MSS).
3. Server places that cookie-derived value inside its own Initial Sequence Number (`ISN`) and sends `SYN-ACK`.
4. Client returns the final `ACK` (acknowledging `server_ISN + 1`).
5. Server validates `(ack_num - 1)` against the recomputed cookie.
6. If valid, the server reconstructs enough state to establish the connection and place it into the completed-connection path.

```mermaid
sequenceDiagram
  participant C as Client
  participant K as Server kernel
  C->>K: SYN
  Note over K: Compute SYN cookie - avoid normal per-request SYN state
  K->>C: SYN-ACK (cookie-derived server sequence number)
  C->>K: ACK
  Note over K: Validate cookie and reconstruct request state
  K->>K: Establish connection
  Note over K: Connection becomes eligible for accept queue
```

### 13.3 Simplified cookie concept

```text
cookie = keyed_function(
    client_ip,
    client_port,
    server_ip,
    server_port,
    client_initial_sequence,
    time_bucket,
    secret,
    encoded_options
)
```

*This is an explanatory abstraction, not the exact Linux algorithm. Real implementations have precise bit layouts, validation windows, cryptographic details (e.g., SipHash), and TCP-option encoding constraints.*

### 13.4 Why SYN cookies help

Without cookies, a flood of incomplete `SYN` packets can fill ordinary per-request state. With cookies, the server skips storing normal state for each incomplete request and validates the returned cookie only if the final `ACK` actually arrives — making SYN cookies an effective defense against SYN request-state exhaustion.

### 13.5 Linux setting

```bash
sysctl net.ipv4.tcp_syncookies
```

Common documented values:

- **`0`:** Disabled
- **`1`:** Enable as a fallback when the SYN backlog overflows (recommended default)
- **`2`:** Enable unconditionally (useful for testing, not a default production recommendation)

### 13.6 Limitations

SYN cookies are **not** a complete DDoS solution:

- They do not eliminate incoming packet bandwidth.
- The server still must receive and process every incoming `SYN` packet.
- Computing hashes and sending `SYN-ACK` responses still consumes CPU and outbound capacity.
- Cookie-based handshakes have constraints on which TCP options (like Window Scaling or SACK, unless encoded via timestamps) can be preserved.
- They do not automatically protect firewall connection-tracking (`conntrack`) tables.
- They do not protect application CPU after a connection is established.
- They do not replace rate limiting, upstream filtering, capacity planning, or edge DDoS mitigation.

> [!note] Core lesson
> SYN cookies protect a particular resource: ordinary incomplete-handshake request state. They do not make the entire network stack immune to attack.

---

## 14. Cloudflare's SYN-flood experience and mitigation

![Cloudflare Logo](images/cloudflare-logo.svg)
*Official Cloudflare logo source: [Wikimedia Commons file page](https://commons.wikimedia.org/wiki/File:Cloudflare_Logo.svg). Included only as an identifying image; not a diagram of Cloudflare's network.*

### 14.1 The historical Cloudflare engineering article

Cloudflare published [*SYN packet handling in the wild*](https://blog.cloudflare.com/syn-packet-handling-in-the-wild/), (January 2018), explaining an important scale problem:

- SYN cookies are useful for smaller SYN floods.
- At Cloudflare's scale, attacks can reach extremely high packet rates (tens of millions of packets per second).
- Sending a cryptographically verifiable `SYN-ACK` for every malicious `SYN` can itself create enormous CPU load and outbound network traffic.
- Cloudflare therefore described **dropping malicious `SYN` packets at the firewall layer** instead of responding to all of them.
- The article describes using **p0f SYN fingerprints compiled to BPF** and an automation system called **Gatebot** to detect and deploy mitigations.

*Note: This article is historical engineering material (2018) and should not be treated as a complete description of Cloudflare's current production architecture.*

### 14.2 Why SYN cookies alone were not enough at Cloudflare scale

SYN cookies address per-request memory allocation, but they do not make the packet-processing and `SYN-ACK` response path free. At extreme packet rates, crafting and transmitting millions of `SYN-ACK` packets wastes CPU and egress capacity on spoofed/malicious traffic. Dropping malicious packets **earlier in the receive path** avoids doing that work altogether.

### 14.3 TCP fingerprinting and `p0f`

Different TCP stacks and OS implementations produce distinctive `SYN` header signatures. Potential fingerprint signals include:

- TCP option types
- TCP option ordering
- Initial window size
- Maximum segment size (MSS)
- Window scaling factor
- Timestamp behavior
- Other IP/TCP packet flags and characteristics

**`p0f`** is a passive operating-system fingerprinting tool that infers OS/network-stack traits from observed `SYN` packets. Cloudflare's article describes compiling `p0f` SYN fingerprints into BPF bytecode for high-speed filtering.

> [!warning] Fingerprinting Limitation
> A fingerprint is a **signal**, not proof of maliciousness. Different systems can share fingerprints, legitimate traffic can look unusual, and attackers can imitate packet characteristics. Fingerprinting must be part of a broader detection/mitigation strategy.

### 14.4 BPF and eBPF

**BPF** originally referred to Berkeley Packet Filter. Modern Linux provides **extended BPF (`eBPF`)**, a programmable in-kernel virtual machine used across networking, observability, and security.

A simplified filtering path:

```mermaid
flowchart LR
  P["Incoming Packet"] --> BPF["Early Packet Filter / BPF Hook (Policy & Packet Signals)"]
  BPF -->|"Malicious or disallowed"| Drop["Drop Packet Immediately"]
  BPF -->|"Allowed"| Stack["Continue Through Networking Stack -> TCP & Socket Lookup"]
```

Actual hooks vary by deployment:

- **`XDP` (eXpress Data Path):** Runs very early in the receive path — often inside the NIC driver context *before* normal Linux `sk_buff` (`skb`) allocation when supported.
- **`TC` BPF:** Runs in the traffic-control subsystem.
- **Socket / cgroup BPF:** Applies policies at socket-related hooks.
- **Other BPF hooks:** Support tracing, observability, and security.

### 14.5 Gatebot

Cloudflare's 2018 article describes **Gatebot** as an automation control loop used to detect attacks and deploy mitigations globally:

```text
Observe network traffic
  --> Detect unusual traffic / DDoS pattern
  --> Analyze attack characteristics
  --> Create or select mitigation
  --> Deploy filtering policy
  --> Monitor mitigation and traffic
```

*This illustrates the general automation control loop; modern Cloudflare components have evolved further.*

### 14.6 Reverse proxying and TCP termination

A reverse proxy such as Cloudflare's edge service terminates a visitor's TCP connection and opens a **separate** connection to the origin:

```mermaid
sequenceDiagram
  participant V as Visitor
  participant E as Cloudflare Edge (Reverse Proxy)
  participant O as Origin Server

  V->>E: TCP Handshake (Connection A)
  E->>V: SYN-ACK
  V->>E: ACK
  Note over V,E: Client-side TCP connection established
  E->>O: TCP Handshake (Connection B)
  O->>E: SYN-ACK
  E->>O: ACK
  Note over E,O: Separate origin-side TCP connection established
  V->>E: HTTP Request
  E->>O: Proxied Request
  O->>E: HTTP Response
  E->>V: Proxied Response
```

These are two independent TCP connections (`Visitor ↔ Edge` and `Edge ↔ Origin`). The edge absorbs client TCP complexity, applies filtering/rate limits, and pools connections to the origin — provided the origin firewall restricts direct public access!

### 14.7 Anycast and distributed edge networks

**Anycast** allows multiple edge data centers worldwide to advertise the same IP prefix via BGP. Internet routing directs each visitor to a topologically nearby edge location:

```text
Users around the world
  --> Same advertised Anycast service IP
  --> Edge location A | Edge location B | Edge location C
  --> Protected origin / service
```

Anycast spreads volumetric flood traffic across many data centers and increases total mitigation capacity, though capacity, routing engineering, and stateful scrubbing still matter.

### 14.8 Cloudflare's modern Advanced TCP Protection

Cloudflare's current documentation describes **Advanced TCP Protection** (powered by `flowtrackd`) as a stateful TCP inspection system protecting against:

- SYN floods (including randomized SYN and SYN-ACK floods)
- Out-of-state TCP attacks (such as randomized ACK and RST floods)
- Attacks targeting a specific destination IP/port or across an entire IP prefix
- Connection tracking synchronized across Cloudflare data centers

When configured thresholds are exceeded, it challenges new connection-initiation packets and drops out-of-state packets that do not belong to tracked TCP flows.

### 14.9 Cloudflare's layered defense: the takeaway

No single mechanism solves every DDoS problem. Large-scale mitigation combines:

- Distributed network capacity and Anycast routing
- Early packet filtering (`XDP` / `eBPF`)
- Stateful TCP validation (`flowtrackd`)
- SYN cookies where appropriate
- Reverse-proxy TCP termination
- Rate thresholds and traffic analysis
- Automated detection and mitigation deployment
- Origin IP protection and strict firewall access controls

---

## 15. NAT, `conntrack`, firewalls, and load balancers

The lecture discusses the NIC, while **NAT** and **`conntrack`** are distinct parts of the route from client to backend. These concepts must not be confused.

### 15.1 What is NAT?

**NAT (Network Address Translation)** modifies IP address fields in packet headers as traffic crosses a router or gateway. With **Port Address Translation (PAT / NAPT)**, it also translates Layer 4 port numbers.

Common home-network example (Source NAT):

```text
Laptop on private LAN (192.168.1.20:52000)
  |
  v Home router performs Source NAT
  |
  v Public Internet sees (198.51.100.10:61000)
```

The router records translation state so return packets can be rewritten back to the laptop.

### 15.2 Destination NAT / port forwarding

For inbound traffic, a router or load balancer may perform **Destination NAT (DNAT)**:

```text
Client
  |
  v Public router address:443
  | (DNAT / port forwarding)
  v Private server address (10.0.0.20:8443)
```

### 15.3 NAT is not the TCP handshake

NAT rewrites addresses and ports; it does **not** perform the endpoint TCP handshake or replace either endpoint's TCP state machine.

### 15.4 What is `conntrack`?

Linux connection tracking (**`conntrack`**) tracks active network flows through the kernel stack, commonly powering stateful firewalls and NAT. It stores original and translated 5-tuples (`protocol`, `src IP`, `src port`, `dst IP`, `dst port`) so returning packets match existing flows.

> [!important] Crucial `conntrack` Caveat
> **SYN cookies protect the TCP listener's SYN queue**, but they do **not** automatically protect a firewall's or NAT gateway's **`conntrack` table**! Under high connection floods, `nf_conntrack` can fill up and drop packets long before traffic even reaches `listen()` or SYN cookies.

### 15.5 Netfilter

**Netfilter** is the Linux framework backing packet filtering (`nftables` / `iptables`), NAT, and `conntrack`:

```text
Incoming packet
  |
  v Network interface / driver
  |
  v Linux networking stack & Netfilter hooks
  |   +--> firewall decision (accept/drop)
  |   +--> conntrack lookup/update (where configured)
  |   +--> NAT translation (where configured)
  v
Routing -> local TCP socket processing or forwarding
```

### 15.6 Load balancer versus NAT versus reverse proxy

- **NAT gateway / router:** Translates IP addresses and sometimes ports (`SNAT` / `DNAT`).
- **Stateful firewall:** Allows or drops packets based on rules and tracked connection state (`conntrack`).
- **Layer 4 load balancer:** Distributes TCP/UDP flows across backends, often without inspecting HTTP. (May use NAT, Direct Server Return, or L4 proxying.)
- **Layer 7 reverse proxy:** Terminates TCP/TLS, parses application protocols like HTTP/gRPC, and opens separate upstream connections to backends.
- **Backend application:** Executes business logic and returns application responses.

---

## 16. Reverse proxies and why they protect origins

A reverse proxy sits between Internet clients and backend application servers:

```text
Internet clients
  |
  v Reverse proxy / API gateway
  |   +----> Backend service A
  |   +----> Backend service B
  |   +----> Backend service C
```

Common responsibilities:

- Accept client TCP connections rapidly
- TLS termination
- HTTP parsing and routing
- Authentication or edge security policy
- Rate limiting
- Request buffering (protecting backends from slowloris / slow clients) and timeouts
- Load balancing & upstream connection pooling (keeping persistent connections open to avoid repeated TCP/TLS handshakes!)
- Health checks
- Observability and access logs

### 16.1 Why accept connections quickly?

An edge proxy is engineered (via event-driven I/O, tuning, and workers) to drain its accept queue fast and shield upstream apps from raw Internet connection bursts. Still, "accept as fast as possible" is not the only goal — it must enforce bounded queues, backpressure, timeouts, and memory limits.

### 16.2 Keep the origin private

If using a reverse proxy or CDN, configure the origin firewall to accept inbound application traffic **only** from trusted proxy IPs or private VPC links. Otherwise, attackers can bypass edge protections and strike the origin IP directly.

---

## 17. CPU, RSS, NAPI, DMA, and networking performance

Networking consumes real CPU — especially under high connection rates.

### 17.1 Connection rate versus packet rate

Keep these four workload dimensions separate:

- **New connections per second:** Driven by TCP 3-way handshakes, socket allocation, and TLS key exchange.
- **Packets per second (PPS):** Driven by header parsing, routing, Netfilter, and small messages.
- **Bytes per second (Bandwidth):** Throughput and memory/bus transfer.
- **Requests per second (RPS):** Application parsing and business-logic cost.

### 17.2 CPU work during connection establishment

For every incoming connection, the kernel executes substantial work:

- Parse Ethernet/IP/TCP headers and validate checksums/flags
- Run routing and firewall/`conntrack` lookups
- Look up the listening socket hash table
- Allocate/manage SYN request state or compute SYN cookies
- Maintain sequence/acknowledgment numbers and timers
- Move established sockets into the accept queue and allocate FDs
- Generate `SYN-ACK` packets

### 17.3 Do networking tasks need dedicated CPU cores?

High-throughput deployments may use **RSS**, queue-to-CPU affinity, CPU pinning, and NUMA-aware placement to scale packet handling across cores. However, it is **not** a universal rule that cloud VMs always reserve two dedicated cores purely for networking — virtualization, provider hypervisors, and instance families vary.

### 17.4 Why colocating database, proxy, and application can hurt benchmarks

Running a database, reverse proxy, and backend app on one machine forces them to compete for shared CPU cores, memory bandwidth, disk IOPS, and kernel networking locks. Colocation is fine for small environments or dev setups, but benchmarks run on a single host always measure contention among all co-located services.

---

## 18. Diagnosing a browser that keeps loading

A browser spinner alone never reveals *which* layer is stalled — DNS, TCP handshake, accept queue, TLS handshake, reverse proxy, application event loop, database pool, or response transmission.

### 18.1 Troubleshooting flow

```mermaid
flowchart TD
  Start["Browser keeps loading"] --> DNS{"DNS resolves?"}
  DNS -->|"No"| FixDNS["Investigate DNS resolution"]
  DNS -->|"Yes"| TCP{"TCP handshake completes?"}
  TCP -->|"No"| FixTCP["Inspect route, firewall, SYN/SYN-ACK, listener & queues"]
  TCP -->|"Yes"| TLS{"TLS completes?"}
  TLS -->|"No"| FixTLS["Inspect TLS configuration, certificates, handshake"]
  TLS -->|"Yes"| HTTP{"HTTP request reaches proxy/backend?"}
  HTTP -->|"No"| FixProxy["Inspect proxy routing, upstream connectivity & logs"]
  HTTP -->|"Yes"| App{"Application responds?"}
  App -->|"No"| FixApp["Inspect CPU, blocked event loop, thread pool & app logs"]
  App -->|"Yes"| DB{"Database or dependency slow?"}
  DB -->|"Yes"| FixDB["Inspect query plan, pool exhaustion & dependency latency"]
  DB -->|"No"| FixResp["Inspect response buffering/transmission & client"]
```

### 18.2 Useful diagnostic questions

- Did DNS resolve to the expected IP?
- Did the TCP 3-way handshake complete (`SYN` -> `SYN-ACK` -> `ACK`)?
- Is the connection `ESTABLISHED` in the kernel, yet stuck unaccepted in the accept queue?
- Did the TLS handshake finish?
- Did the reverse proxy receive the request and forward it upstream?
- Did the backend receive it?
- Is the backend event loop blocked by synchronous CPU work?
- Is the database connection pool exhausted?
- Is a downstream HTTP service slow?
- Is the response generated but stuck behind slow client reads or proxy buffering?

### 18.3 Why packet capture matters

A packet capture (`tcpdump` / Wireshark) proves definitively whether `SYN`, `SYN-ACK`, and `ACK` crossed the wire — separating network/TCP failures from application hangs. Combine packet captures with `ss`, `/proc` limits, proxy logs, app traces, and DB metrics.

---

## 19. Practical Linux commands and what their output means

### 19.1 Show listening TCP sockets

```bash
sudo ss -lntp
```

Look for `Local Address:Port`, `Peer Address:Port`, `State` (`LISTEN`), and process info. (Note: `Recv-Q` on a `LISTEN` socket shows current connections waiting in the accept queue; `Send-Q` shows the effective backlog cap `min(backlog, somaxconn)`!)

### 19.2 Show established TCP connections

```bash
sudo ss -tnp state established
```

### 19.3 Summarize socket usage

```bash
sudo ss -s
```

### 19.4 Inspect a particular port

```bash
sudo ss -lntp 'sport = :8080'
```

### 19.5 Inspect file descriptor limits

```bash
ulimit -n
cat /proc/<PID>/limits
ls -l /proc/<PID>/fd | wc -l
```

Check **`Max open files`** in `/proc/<PID>/limits`, because `systemd` services often have different limits than your interactive shell's `ulimit -n`.

### 19.6 Inspect system-wide file handle limits

```bash
cat /proc/sys/fs/file-max
cat /proc/sys/fs/file-nr
```

### 19.7 Inspect TCP and listen overflow counters

```bash
nstat -az | grep -E 'Syncookies|ListenOverflows|ListenDrops|TCPReqQFull'
```

What each counter means:

- **`TcpExtSyncookiesSent`:** Number of SYN cookies sent under SYN queue pressure.
- **`TcpExtSyncookiesRecv`:** Valid cookie `ACK` responses received.
- **`TcpExtSyncookiesFailed`:** Cookie validation failures (invalid/expired cookies).
- **`TcpExtListenOverflows`:** Events where the completed-connection accept queue overflowed!
- **`TcpExtListenDrops`:** Listen-related packet drops (includes `ListenOverflows` and other listener drop reasons).
- **`TcpExtTCPReqQFullDoCookies`:** Request queue full events handled via SYN cookies (kernel-version dependent).
- **`TcpExtTCPReqQFullDrop`:** Request queue full drop events when cookies were not used (kernel-version dependent).

*Values are cumulative since boot/reset; measure the delta across a known interval to find the live drop rate.*

### 19.8 Inspect kernel networking settings

```bash
sysctl net.core.somaxconn
sysctl net.ipv4.tcp_max_syn_backlog
sysctl net.ipv4.tcp_syncookies
sysctl net.ipv4.tcp_abort_on_overflow
```

### 19.9 Capture TCP traffic on port 8080

```bash
sudo tcpdump -ni any 'tcp port 8080'
```

Filter specifically for `SYN` packets (this flag filter works for IPv4):

```bash
sudo tcpdump -ni any 'tcp port 8080 and (tcp[tcpflags] & tcp-syn != 0)'
```

Save a `.pcap` for Wireshark:

```bash
sudo tcpdump -ni any -w backend-traffic.pcap 'tcp port 8080'
```

> [!warning] Privacy Warning
> Packet captures may contain sensitive metadata and unencrypted payloads. Store and share `.pcap` files carefully.

### 19.10 Check interface counters

```bash
ip -s link
```

### 19.11 Check CPU and process threads

```bash
top
htop
ps -T -p <PID>
```

### 19.12 A practical 7-step diagnostic sequence

```bash
# 1. Is the service listening? (Check Recv-Q vs Send-Q too)
sudo ss -lntp

# 2. How many TCP connections exist?
sudo ss -s

# 3. What states are connections in?
sudo ss -tan

# 4. Are listen/SYN overflow counters increasing?
nstat -az | grep -E 'Syncookies|ListenOverflows|ListenDrops|TCPReqQFull'

# 5. What are the queue-related kernel settings?
sysctl net.core.somaxconn net.ipv4.tcp_max_syn_backlog net.ipv4.tcp_syncookies

# 6. Is traffic reaching the host?
sudo tcpdump -ni any 'tcp port 8080'

# 7. Is the process hitting its FD limit?
cat /proc/<PID>/limits
```

---

## 20. Common misconceptions corrected

- **"The application performs the TCP handshake."** → *Correction:* The kernel TCP stack normally performs the 3-way handshake for a kernel TCP socket.
- **"The connection is inside the backend process as soon as TCP completes."** → *Correction:* It first waits in the kernel's completed-connection **accept queue** until the app retrieves it.
- **"`accept()` copies the connection into process memory."** → *Correction:* `accept()` allocates and returns a new integer **file descriptor** referring to the kernel-managed connected socket; buffers and TCP state stay in kernel space.
- **"The listening FD becomes the client FD."** → *Correction:* The listener FD remains open and continues listening; each accepted client gets a brand-new FD.
- **"A file descriptor is the connection."** → *Correction:* It is a process-local integer handle pointing via the process FD table to a kernel open file/socket object.
- **"A socket and a connection are identical."** → *Correction:* A listening socket is a passive endpoint; each accepted connected socket represents one individual TCP connection.
- **"Every `SYN` always occupies a normal SYN queue entry."** → *Correction:* SYN cookies avoid normal per-request SYN state in cookie mode.
- **"`listen(backlog)` sets the SYN queue size."** → *Correction:* On modern Linux it controls the **completed accept queue** (capped by `somaxconn`); incomplete requests are limited by the same backlog value in current kernels, plus `tcp_max_syn_backlog` (section 6.4).
- **"A full accept queue always produces the exact same packet response."** → *Correction:* Behavior depends on kernel configuration (`tcp_abort_on_overflow`) and TCP state; `ACK` drops, retransmissions, `RST`, and timeouts can occur.
- **"A blocking `accept()` wastes 100% of a CPU core."** → *Correction:* A blocked thread sleeps (`TASK_INTERRUPTIBLE`); it is not busy-spinning.
- **"`epoll` completes the `read()` or `accept()` for you."** → *Correction:* `epoll` only reports **readiness**; the application still executes the `accept()`/`read()`/`write()` syscalls.
- **"`io_uring` automatically makes every program asynchronous."** → *Correction:* The application or runtime must explicitly submit SQEs (`io_uring_enter`/`SQPOLL`) and reap CQEs.
- **"Node.js `async/await` uses `io_uring` natively."** → *Correction:* Standard Node.js uses `libuv` (`epoll` for sockets + worker thread pool for file/crypto/DNS on Linux), not automatic `io_uring`.
- **"SYN cookies stop all DDoS attacks."** → *Correction:* They mainly protect incomplete-handshake request-state memory; they do not save ingress bandwidth, `SYN-ACK` egress CPU, or `conntrack` tables.
- **"NAT performs the TCP handshake."** → *Correction:* NAT rewrites IP addresses/ports; endpoint TCP stacks run the handshake.
- **"NIC and kernel are the same thing."** → *Correction:* The NIC is hardware (with DMA/offloads/RSS); the kernel driver and networking stack execute IP/TCP logic.
- **"Binding to `0.0.0.0` guarantees Internet exposure."** → *Correction:* It binds all local IPv4 interfaces; firewalls, security groups, and routing determine actual reachability.
- **"More backlog always fixes overload."** → *Correction:* Larger queues absorb short bursts, but cannot fix a sustained arrival rate exceeding accept/service rate.
- **"A reverse proxy makes the origin impossible to attack."** → *Correction:* The origin firewall must lock down direct public access; otherwise attackers can bypass the proxy.

---

## 21. End-to-end diagrams and lifecycle recap

### 21.1 Complete TCP connection lifecycle

```text
Client initiates connection
  |
  v
Network path (routers, firewall, NAT / conntrack if configured)
  |
  v
Server NIC receives frame -> Driver / DMA / NAPI / RSS processing
  |
  v
Linux networking stack (IP and TCP processing) -> Find matching listening socket
  |
  +--> SYN request state / SYN-cookie path -> Kernel sends SYN-ACK
  |
  +--> Client sends final ACK -> Kernel validates handshake
  |
  v
Established connection enters Accept Queue
  |
  v
Application accepts (blocking accept / epoll + accept4 / io_uring multishot accept)
  |
  v
Kernel installs & returns new connected-socket FD
  |
  v
Application reads/writes via FD (TLS + HTTP + business logic + DB)
  |
  v
Response sent -> Connection stays open (keep-alive / pool) or closes (FIN / TIME_WAIT)
```

### 21.2 The two queues

```text
Incoming SYN ---> [ SYN / Request Queue ] ---> Final ACK validates handshake ---> [ Accept Queue ] ---> accept() / io_uring ---> New Connected FD
```

### 21.3 One listener, many clients

```text
Listening socket FD 3
  ├── Accepted socket FD 4  (Client A)
  ├── Accepted socket FD 5  (Client B)
  ├── Accepted socket FD 6  (Client C)
  └── Accepted socket FD 7  (Client D)
```

### 21.4 Final mental model

Remember these seven points:

1. The NIC receives frames; Linux processes them through DMA, NAPI, RSS, and the networking stack.
2. The kernel TCP stack normally performs the 3-way handshake.
3. Incomplete handshake requests (SYN queue) and completed connections (Accept queue) live in separate logical queues.
4. The accept queue can hold fully `ESTABLISHED` TCP connections that the application has not called `accept()` on yet.
5. `accept()` allocates and returns a new file descriptor handle for a connected socket; it does not copy TCP state into userspace memory.
6. `epoll` reports readiness (`EPOLLIN`/`EPOLLOUT`); **`io_uring`** executes submitted completion operations (even arming async kernel wait-queue watchers when the accept queue is empty, and supporting persistent **multishot accept** on Linux 5.19+).
7. SYN cookies, `eBPF`/`XDP` filtering, reverse proxies, Anycast, and stateful TCP inspection protect different resources and work together as layered defenses.

---

## 22. Glossary

- **`ACK`:** TCP acknowledgment flag.
- **Anycast:** Routing method where multiple edge locations advertise the same IP prefix.
- **API gateway:** Edge entry point that routes and applies policies to API requests.
- **Accept queue:** Queue holding completed `ESTABLISHED` TCP connections waiting for application acceptance.
- **`BPF` / `eBPF`:** Programmable in-kernel infrastructure used for packet filtering, networking, tracing, and security.
- **Backlog:** Requested queue limit for completed connections waiting on a listener (`listen(fd, backlog)`).
- **`C10K`:** Engineering challenge of efficiently handling ~10,000 concurrent connections on one server.
- **`conntrack`:** Linux connection tracking table used by stateful firewalls and NAT.
- **`CQE`:** `io_uring` Completion Queue Entry (16 bytes: `user_data`, `res`, `flags`).
- **`DMA`:** Direct Memory Access — NIC transfers packet data directly to/from RAM without CPU byte-by-byte copying.
- **`DoS` / `DDoS`:** Denial of Service / Distributed Denial of Service.
- **Edge proxy:** Reverse proxy deployed close to users at the network edge.
- **`epoll`:** Scalable Linux I/O readiness notification API ($O(k)$ ready list).
- **`FD`:** File descriptor — process-local integer handle referencing an open kernel resource.
- **`FIN`:** TCP flag used to gracefully close one direction of a connection.
- **Four-tuple:** `(source IP, source port, destination IP, destination port)` uniquely identifying a TCP flow.
- **`IOCP`:** I/O Completion Ports — Windows completion-based asynchronous I/O facility.
- **`ISN`:** Initial Sequence Number exchanged during the TCP 3-way handshake.
- **`io_uring`:** Modern Linux completion-based asynchronous I/O interface using shared SQ/CQ ring buffers.
- **`IP`:** Internet Protocol (Layer 3 addressing and routing).
- **`libuv`:** Cross-platform C library powering Node.js's event loop (`epoll`/`kqueue`/`IOCP`) and thread pool.
- **`NAT`:** Network Address Translation (rewriting IP/port headers across gateways).
- **`NAPI`:** Linux kernel networking mechanism combining interrupts with batched polling under load.
- **`NIC`:** Network Interface Card/Controller.
- **Netfilter:** Linux kernel framework behind packet filtering (`nftables`), NAT, and `conntrack`.
- **`p0f`:** Passive OS/network-stack fingerprinting tool based on `SYN` packet signatures.
- **`poll` / `select`:** Classic $O(n)$ readiness-monitoring system calls.
- **`RSS`:** Receive Side Scaling — hardware flow hashing across multiple NIC receive queues and CPU cores.
- **`SQE`:** `io_uring` Submission Queue Entry (64 bytes).
- **`SQPOLL`:** `io_uring` kernel polling mode (`io_uring-sq` thread) enabling syscall-free submissions.
- **`SYN`:** TCP connection-initiation flag.
- **SYN cookie:** Technique encoding handshake state into the server's `ISN` to avoid per-request SYN state allocation.
- **SYN flood:** DoS attack sending large volumes of `SYN` packets to exhaust state or bandwidth.
- **SYN queue:** Logical queue/state holding incomplete half-open TCP handshakes.
- **`TCP`:** Transmission Control Protocol (Layer 4 reliable ordered byte stream).
- **`TLS`:** Transport Layer Security (cryptographic layer for HTTPS).
- **`XDP`:** eXpress Data Path — ultra-early programmable eBPF packet hook inside the NIC driver path.
- **`somaxconn`:** Linux sysctl cap (`net.core.somaxconn`) on the completed-connection accept queue backlog.

---

## 23. Knowledge-check questions

Try to answer these without looking back at earlier sections:

1. Which component normally performs the TCP three-way handshake on a Linux server?
2. What is the difference between a listening socket and a connected socket?
3. What does the SYN/request queue represent?
4. What does the accept queue contain?
5. What happens when blocking `accept()` is called while the accept queue is empty?
6. What changes when the listening socket is non-blocking (`O_NONBLOCK`), and how does `epoll` help?
7. What happens inside the kernel when an `io_uring` `IORING_OP_ACCEPT` SQE finds an **empty** accept queue?
8. Does `accept()` return the original listening descriptor or a new descriptor?
9. Does the kernel copy the complete TCP connection into application memory?
10. Can one process manage thousands of connected sockets without thousands of threads?
11. What is the difference between readiness (`select`/`poll`/`epoll`) and completion (`io_uring`/`IOCP`)?
12. What does multishot accept do, and what does `IORING_CQE_F_MORE` indicate?
13. Why does `epoll_ctl()` fail with `EPERM` on regular disk files while `io_uring` supports native file I/O?
14. What does `listen(backlog)` control on modern Linux, and what controls the SYN queue?
15. What resource does a SYN flood try to exhaust?
16. How do SYN cookies avoid ordinary per-request state for incomplete handshakes?
17. Why were SYN cookies alone insufficient for the extreme packet rates described in Cloudflare's historical article?
18. What did Cloudflare's article say about `p0f`, BPF, and Gatebot?
19. How are NAT and TCP connection establishment different?
20. Why can `conntrack` still be a resource bottleneck when SYN cookies are enabled?
21. How does a reverse proxy create separate client-side and origin-side connections?
22. Why does a full accept queue not necessarily mean the application has reached its maximum possible concurrent connection count?
23. Why is a browser loading spinner insufficient evidence that the backend's business logic is slow?
24. Which Linux commands help inspect listeners (`Recv-Q`/`Send-Q`), FD limits, packet captures, and TCP overflow counters?

---

## 24. References and further reading

### Linux manuals and kernel documentation

- [`listen(2)` — Linux manual](https://man7.org/linux/man-pages/man2/listen.2.html) — listening sockets, backlog, and queue semantics.
- [`accept(2)` — Linux manual](https://man7.org/linux/man-pages/man2/accept.2.html) — accepting connections and returned descriptors.
- [`socket(2)` — Linux manual](https://man7.org/linux/man-pages/man2/socket.2.html) — creating sockets.
- [`bind(2)` — Linux manual](https://man7.org/linux/man-pages/man2/bind.2.html) — associating a socket with a local address.
- [`tcp(7)` — Linux manual](https://man7.org/linux/man-pages/man7/tcp.7.html) — Linux TCP behavior and options.
- [Linux NAPI documentation](https://docs.kernel.org/networking/napi.html) — packet event and polling mechanism.
- [Linux networking scaling documentation](https://docs.kernel.org/networking/scaling.html) — RSS, receive queues, and scaling.
- [`io_uring_multishot(7)` — Linux manual](https://man7.org/linux/man-pages/man7/io_uring_multishot.7.html) — multishot operations and completion flags.
- [`io_uring_prep_multishot_accept(3)` — Linux manual](https://man7.org/linux/man-pages/man3/io_uring_prep_multishot_accept.3.html) — multishot accept API.
- [Linux IP sysctl documentation](https://docs.kernel.org/networking/ip-sysctl.html) — TCP and networking kernel settings.

### Cloudflare

- [SYN packet handling in the wild](https://blog.cloudflare.com/syn-packet-handling-in-the-wild/) — historical article discussing SYN cookies, high packet rates, `p0f` fingerprints compiled to BPF, and Gatebot.
- [Advanced TCP Protection](https://developers.cloudflare.com/ddos-protection/advanced-ddos-systems/overview/advanced-tcp-protection/) — current documented stateful TCP protection (`flowtrackd`), SYN flood and out-of-state TCP protection.
- [Cloudflare DDoS protection](https://developers.cloudflare.com/magic-transit/ddos/) — overview of DDoS mitigation layers.
- [Advanced DDoS Protection concepts](https://developers.cloudflare.com/ddos-protection/advanced-ddos-systems/concepts/) — rule scopes, thresholds, and mitigation concepts.
- [Conntrack tales — one thousand and one flows](https://blog.cloudflare.com/conntrack-tales-one-thousand-and-one-flows/) — connection-tracking behavior and operational lessons.
- [Cloudflare press kit](https://www.cloudflare.com/press/press-kit/) — official brand and network imagery.

---

## How to study these notes

Recommended order:

1. **Sections 2–8:** Understand TCP, listening sockets, queues, `accept()`, and file descriptors.
2. **Sections 9–10:** Understand blocking/non-blocking/async I/O, `select`/`poll`/`epoll`, and `io_uring` (including empty accept-queue handling and multishot accept).
3. **Sections 11–14:** Understand overload, SYN floods, SYN cookies, and Cloudflare mitigation.
4. **Sections 15–17:** Understand NAT, `conntrack`, reverse proxies, and networking performance.
5. **Sections 18–20:** Practice diagnosing problems and correcting misconceptions.

Run the safe inspection commands in Section 19 on a Linux machine. Avoid changing production kernel settings until you understand the workload and have a rollback plan.

> [!tip] Central Idea
> TCP connection establishment is mostly kernel work. The backend application asks the kernel to listen and later accept connections. The kernel manages TCP state and queues; the application receives an integer file descriptor that it uses to communicate over each accepted connection.
