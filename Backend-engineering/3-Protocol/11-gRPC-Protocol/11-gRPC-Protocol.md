---
title: gRPC — Protobuf Contracts, 4 Streaming Modes, Node.js Lab & Microservice Architecture
tags:
  - backend-engineering
  - networking
  - grpc
  - protobuf
  - http2
  - microservices
  - service-mesh
  - streaming
type: technical-note
status: active
source: Hussein Nasser — Backend Engineering Course · gRPC Deep Dive
related:
  - "[[Backend-engineering/3-Protocol/9-HTTP2-Protocol/9-HTTP2-Protocol|9. HTTP/2 Protocol]]"
  - "[[Backend-engineering/3-Protocol/10-HTTP3-Protocol/10-HTTP3-Protocol|10. HTTP/3 & QUIC]]"
  - "[[Backend-engineering/3-Protocol/12-WebRTC-Protocol/12-WebRTC-Protocol|12. WebRTC Protocol]]"
  - "[[Backend-engineering/2-Communication-patterns/3-Serialization-Formats/1.Serialization-Formats|Serialization Formats (JSON vs. Protobuf)]]"
  - "[[Backend-engineering/2-Communication-patterns/7-Communication-patterns/8.Sidecar-Pattern|Sidecar Pattern]]"
  - "[[Sys Design/Microservices|Microservices]]"
---

# 🔌 gRPC — Contract-First Microservice Communication Over HTTP/2

**gRPC** (originally created at Google; officially a recursive acronym, *gRPC Remote Procedure Calls*) is a high-performance RPC framework built on top of **HTTP/2** and **Protocol Buffers (`protobuf`)**. Instead of hand-writing HTTP endpoints, JSON serializers, and client SDKs for every programming language, you define your service contract once in a `.proto` file and let gRPC generate compact, strongly typed client and server stubs across languages.

### Quick Mental Model

- **Built natively on HTTP/2:** Reuses HTTP/2's multiplexed binary streams (`RST_STREAM` cancellation, flow control, header compression) to support unary calls, client streaming, server streaming, and bidirectional streaming in a single protocol.
- **Protocol Buffers (`proto3`) payload:** Binary, compact, schema-enforced wire format — far smaller and faster to serialize than plain JSON.
- **Microservice de facto standard, browser exception:** Browsers do **not** expose raw HTTP/2 stream primitives to JavaScript, so browser → backend traffic uses REST/JSON (via an API Gateway) or **gRPC-Web** (via an Envoy proxy), while backend ↔ backend microservices speak native gRPC.

### Topics Covered

- **§1.** Why gRPC Exists — Solving the Client Library Problem (`00:00–04:35`)
- **§2.** The 4 gRPC Communication Modes (`04:35–05:45`)
- **§3.** Hands-On Lab — Todo App in Node.js (Unary + Server Streaming) (`05:45–41:00`)
- **§4.** Pros, Cons, Proxy Rules & Why Spotify Switched from Hermes (`41:00–48:55`)
- **§5.** Real-World Microservice Examples — Browser → Gateway → Multi-Service gRPC Flows
- **§6.** Interview Q&A & Glossary

---

## 1. Why gRPC Exists — The Client Library Problem

![gRPC Client-Server Architecture](images/grpc-client-server-communication.svg)
*Figure 1: Language-neutral `.proto` contract compiled into strongly typed client/server stubs over HTTP/2.*

Every time a team invents or adopts a communication protocol (REST, SOAP, GraphQL, custom TCP), both client and server need libraries written in their own language (Python, Go, Node.js, Java, C#):

- **The maintenance nightmare:** Patching security flaws (like OpenSSL or Log4j) or rolling out new features across hand-maintained SDKs in five different languages is painful and slow.
- **How gRPC solves it:**
  1. You define methods and message schemas once inside a `.proto` contract.
  2. Google's `protoc` compiler (or runtime loader) generates the client stub and server skeleton in almost any language — e.g., a Python client calls a Node.js or Go server as if calling a local function.
  3. All low-level **HTTP/2 framing** is hidden inside the gRPC core runtime.
- **Why gRPC stays on HTTP/2 (not HTTP/3 yet):** gRPC is deeply integrated into HTTP/2's low-level stream framing and existing Layer 7 proxy ecosystem (Nginx, Envoy). Moving the entire runtime to HTTP/3/QUIC requires a compelling payoff beyond what datacenter HTTP/2 already achieves. (Some implementations, such as grpc-dotnet, can already run over HTTP/3, but HTTP/2 is the standard.)

---

## 2. The 4 gRPC Communication Modes

Because HTTP/2 supports bidirectional byte streams, gRPC gives you four patterns under one library:

- **1. Unary RPC (Request → Response):** Client sends 1 request, server returns 1 response (`rpc createTodo(TodoItem) returns (TodoItem);`). Best for standard CRUD lookups and commands.
- **2. Server Streaming RPC (1 Request → Stream of Responses):** Client sends 1 request, server streams back multiple messages (`rpc readTodosStream(noParam) returns (stream TodoItem);`). Ideal for live job progress, log tailing, event feeds, or chunked file downloads.
- **3. Client Streaming RPC (Stream of Requests → 1 Response):** Client streams many chunks, server processes them and replies once (`rpc uploadFile(stream Chunk) returns (UploadReceipt);`). Ideal for large file uploads or IoT/telemetry batching.
- **4. Bidirectional Streaming RPC (Stream ↔ Stream):** Both client and server read and write to independent streams concurrently in any order (`rpc chat(stream Msg) returns (stream Msg);`). Ideal for real-time collaboration, chat, or interactive pipelines.

> [!tip] Always set a deadline
> A gRPC client can attach a **deadline** to any call. When it expires, the call fails with `DEADLINE_EXCEEDED` and is cancelled. There is no useful default deadline, so without one a call can wait forever.

---

## 3. Hands-On Lab — Todo App in Node.js

This example implements both **Unary RPCs** (`createTodo`, `readTodos`) and **Server Streaming** (`readTodosStream`) using `todo.proto`.

### 3.1 The Schema Contract (`todo.proto`)
```protobuf
syntax = "proto3";

package todoPackage;

service Todo {
  rpc createTodo(TodoItem) returns (TodoItem);
  rpc readTodos(noParam) returns (TodoItems);
  rpc readTodosStream(noParam) returns (stream TodoItem);
}

// Protobuf has no bare "void" keyword — use an empty message
message noParam {}

message TodoItem {
  int32 id = 1;
  string text = 2;
}

message TodoItems {
  repeated TodoItem items = 1;
}
```

### 3.2 Setup & Common Pitfalls Caught Live
- Never name your project folder `grpc` when running `npm install grpc`: `npm init -y` uses the folder name as the package name, and npm refuses to install a package inside a project with the exact same name.
- Avoid naming an empty message `void` if your loader/language treats it as a reserved keyword — `noParam {}` avoids parser clashes.
- Use `@grpc/grpc-js` (modern pure-JS successor to the deprecated `grpc` C++ addon) alongside `@grpc/proto-loader`.

```bash
mkdir grpc-todo-demo && cd grpc-todo-demo
npm init -y
npm pkg set type=module   # the code below uses `import` syntax (ES modules)
npm install @grpc/grpc-js @grpc/proto-loader
```

### 3.3 The gRPC Server (`server.js`)
```javascript
import grpc from "@grpc/grpc-js";
import protoLoader from "@grpc/proto-loader";

const packageDef = protoLoader.loadSync("todo.proto", {});
const grpcObject = grpc.loadPackageDefinition(packageDef);
const todoPackage = grpcObject.todoPackage;

const todos = [];

// Unary RPC: create one TodoItem
function createTodo(call, callback) {
  const todoItem = {
    id: todos.length + 1,
    text: call.request.text,
  };
  todos.push(todoItem);
  callback(null, todoItem);
}

// Unary RPC: return entire array at once (bad for 30,000+ rows!)
function readTodos(call, callback) {
  // Key MUST match "items" in TodoItems proto message
  callback(null, { items: todos });
}

// Server Streaming RPC: push one TodoItem at a time
function readTodosStream(call) {
  for (const item of todos) {
    call.write(item);
  }
  call.end();
}

const server = new grpc.Server();
server.addService(todoPackage.Todo.service, {
  createTodo,
  readTodos,
  readTodosStream,
});

// Plaintext for local testing; use ServerCredentials.createSsl() with certs in production
server.bindAsync(
  "0.0.0.0:40000",
  grpc.ServerCredentials.createInsecure(),
  (err) => {
    if (err) throw err;
    // Very old @grpc/grpc-js versions also need server.start() here
    console.log("gRPC Todo server listening on 0.0.0.0:40000");
  }
);
```

### 3.4 The gRPC Client (`client.js`)
```javascript
import grpc from "@grpc/grpc-js";
import protoLoader from "@grpc/proto-loader";

const packageDef = protoLoader.loadSync("todo.proto", {});
const grpcObject = grpc.loadPackageDefinition(packageDef);
const todoPackage = grpcObject.todoPackage;

const text = process.argv[2] || "Walk the dog";

const client = new todoPackage.Todo(
  "localhost:40000",
  grpc.credentials.createInsecure()
);

// 1. Call Unary createTodo
client.createTodo({ id: -1, text }, (err, response) => {
  if (err) return console.error(err);
  console.log("Created:", JSON.stringify(response));

  // 2. Call Server Streaming readTodosStream (scales better than returning huge arrays)
  const call = client.readTodosStream({});
  call.on("data", (item) => {
    console.log("Streamed item:", JSON.stringify(item));
  });
  call.on("end", () => {
    console.log("Server stream finished.");
  });
});
```

Run in two terminals:
```bash
node server.js
node client.js "Study gRPC"
node client.js "Do laundry"
```

---

## 4. Pros, Cons & Why Spotify Switched to gRPC

### Pros
- **Compact & Fast:** Binary Protobuf payloads + HTTP/2 multiplexing cut serialization size and CPU cost vs. verbose JSON over HTTP/1.1.
- **Polyglot Unified Ecosystem:** One `.proto` file generates consistent clients across Go, Python, Node.js, Java, and Rust.
- **4 Streaming Modes + Built-in Cancellation:** Supports request cancellation cleanly over HTTP/2 (`RST_STREAM` cancels the stream ID so the backend can abort wasted work; your handler still has to notice the cancellation and stop).

### Cons
- **Strict Schema Friction:** Teams must maintain and version `.proto` contracts carefully; adding breaking changes across hundreds of files slows rapid schema experimentation compared to flexible REST/JSON. The golden rule for safe changes: **never reuse or renumber a field number**; mark removed ones as `reserved`.
- **Thick Client Runtime:** Generated clients still rely on gRPC libraries that must be updated/patched across services.
- **No Native Browser Support:** Browsers do not expose raw HTTP/2 framing control to JavaScript, so web apps cannot call standard gRPC servers directly without an intermediate **gRPC-Web proxy** (such as Envoy).
- **HTTP/2 Proxying & Connection Fragility:** Dumb Layer 4 load balancers pin a client's single long-lived HTTP/2 TCP socket to **one backend instance** for as long as that connection lives! Production gRPC requires **Layer 7 gRPC-aware load balancing** (Envoy, Nginx, Linkerd, Istio) that inspects individual HTTP/2 streams (or client-side load balancing, e.g. the `round_robin` policy or xDS). Also, if that 1 TCP socket dies or times out at a middlebox, *all* active unary and streaming RPCs on it fail together.
- **Minimal Built-In Rich Errors:** Only coarse gRPC status codes (`NOT_FOUND`, `INVALID_ARGUMENT`) plus a message string, unless you use the richer error model (`google.rpc.Status` details) or custom metadata trailers.

### Case Study: Spotify (`Hermes` → `gRPC`)
Spotify originally built an internal custom protocol called **Hermes** that worked flawlessly technically. Yet they migrated to **gRPC** anyway because **every new hire had to learn proprietary Hermes tooling and libraries from scratch**, whereas gRPC gave them industry-wide familiarity, docs, and tooling out of the box.

> [!tip] Service Mesh Shortcut (Sidecar Pattern)
> In Kubernetes / Cloud-Native clusters using **Envoy / Istio sidecars**, your backend app can even talk simple HTTP/1.1 locally to its localhost sidecar container (turning JSON/REST into gRPC this way needs gRPC-JSON transcoding to be configured), and the sidecars automatically handle **gRPC, mTLS, retries, and Layer 7 load balancing** between pods!

---

## 5. Microservice Examples — How Browser Requests Travel Through Multiple gRPC Services

Because browsers **cannot** make raw HTTP/2 gRPC calls natively, real-world microservice architectures bridge the browser edge and internal gRPC mesh in three main ways.

### Example 1: E-Commerce Checkout (`Browser JSON/HTTPS → API Gateway → Polyglot gRPC Services`)
The most common production pattern: the **Browser speaks regular HTTPS + JSON** to an **API Gateway**, which validates auth and orchestrates multiple polyglot backend microservices over **gRPC**:

```mermaid
sequenceDiagram
    participant Browser as Browser Client (HTTPS / JSON)
    participant GW as API Gateway (NestJS / Node.js)
    participant Auth as Auth Service (Go gRPC)
    participant Inv as Inventory Service (Rust gRPC)
    participant Pay as Payment Service (Go gRPC)
    participant Order as Order Service (Java gRPC)

    Browser->>GW: POST /api/checkout (JSON + JWT)
    Note over GW: Validate JWT & map JSON to Protobuf
    GW->>Auth: VerifyUser(user_id) [Unary gRPC]
    Auth-->>GW: UserVerified(ok=true, tier=PRO)

    GW->>Inv: ReserveStock(items) [Unary gRPC]
    Inv-->>GW: StockReserved(reservation_id)

    GW->>Pay: ChargeCard(amount, idempotency_key) [Unary gRPC]
    Pay-->>GW: PaymentReceipt(tx_id, status=PAID)

    GW->>Order: CreateOrder(user_id, items, tx_id) [Unary gRPC]
    Order-->>GW: OrderCreated(order_id=9482)

    GW-->>Browser: 201 Created (JSON order summary)
```

**Why this works so well:**
- The frontend uses standard `fetch()` / `axios` with zero gRPC tooling.
- Inside your private network, `GW ↔ Auth / Inv / Pay / Order` stay on **persistent HTTP/2 gRPC channels** with tiny binary Protobuf payloads and strict `.proto` type contracts across Go, Rust, Node.js, and Java!

### Example 2: Live Order Tracking / AI Streaming (`Browser gRPC-Web → Envoy Proxy → Backend gRPC Stream`)
When you *do* want Protobuf contracts and streaming directly from browser code (e.g., streaming live logs, stock quotes, or LLM/job progress), put **Envoy** at the edge to translate **gRPC-Web** into native **gRPC over HTTP/2**:

```mermaid
flowchart LR
    B["Browser App\n(gRPC-Web over HTTPS)"] -->|"HTTP/1.1 or HTTP/2\n(gRPC-Web frame)"| ENV["Envoy Proxy\n(Translates gRPC-Web <-> Native gRPC)"]
    ENV -->|"Native gRPC Server Stream\n(HTTP/2 Stream ID 1)"| TRACK["Tracking Service\n(Go gRPC Server)"]
    TRACK -->|"Unary gRPC\nGetDriverGPS()"| GEO["Location Service\n(Python gRPC)"]
    TRACK -->|"Unary gRPC\nGetETA()"| ROUTE["Routing Service\n(C++ gRPC)"]
```

1. Browser calls `TrackOrder({ orderId: 9482 })` using the generated **gRPC-Web** JS client.
2. **Envoy Proxy** intercepts the request, strips/converts gRPC-Web framing into native **HTTP/2 gRPC**, and routes it to `Tracking Service`.
3. `Tracking Service` periodically fetches live coordinates (`Location Service`) and recalculates arrival (`Routing Service`) over internal gRPC, and calls `call.write(etaUpdate)` on its **Server Stream** back through Envoy to the browser!

> [!note] gRPC-Web limitation
> gRPC-Web supports **unary** and **server-streaming** calls only (in the official JS client, server streaming needs the `grpcwebtext` mode). Client streaming and bidirectional streaming are not available from the browser.

### Example 3: Large Video Upload + Sidecar Service Mesh (`Client Streaming + Bidir Status`)
For heavy media pipelines (uploading a 2 GB video and watching transcoding progress):

1. **Client → Upload Gateway (`HTTPS` / `HTTP/3` upload chunks)** → Gateway forwards chunks via **gRPC Client Streaming (`UploadChunk(stream VideoChunk)`)** to `StorageService` (Go), receiving one final `UploadReceipt(file_id)`.
2. **Gateway → `TranscodeService` (`Bidirectional / Server Streaming`):** `TranscodeService` pulls from `StorageService`, converts resolutions (`1080p`, `720p`, `480p`), and streams live percentage frames (`10%`, `45%`, `100%`) back to the Gateway, which pushes progress to the Browser via **SSE** or **WebSockets**.
3. **Sidecars (`Envoy` alongside every pod):** Intercept localhost traffic and automatically handle **Layer 7 gRPC load balancing** (balancing per-RPC across all pods instead of sticking to 1 pod per TCP connection!), **mTLS**, and **circuit breaking**.

---

## 6. Interview Q&A & Glossary

### High-Frequency Interview Questions

- **Why does gRPC require HTTP/2 instead of HTTP/1.1?**
  gRPC relies on HTTP/2's **binary framing, single-connection multiplexing, header compression (`HPACK`), and `RST_STREAM` cancellation** to power Unary, Client Streaming, Server Streaming, and Bidirectional RPCs cleanly.
- **Why can't a browser call a native gRPC server directly?**
  Browsers intentionally hide low-level HTTP/2 stream frames and trailer mechanics from JavaScript APIs (`fetch`/`XHR`). To reach gRPC services from a browser, either terminate REST/JSON at an **API Gateway** or place a **gRPC-Web proxy** (like Envoy) in front of the gRPC server.
- **Why does a normal Layer 4 load balancer break gRPC scaling?**
  HTTP/2 multiplexes thousands of gRPC calls over **one long-lived TCP connection**. A Layer 4 load balancer only balances TCP connections, pinning all requests from a client to **one single backend pod**. You must use a **Layer 7 gRPC-aware proxy** (Envoy, Nginx, Linkerd) to balance individual HTTP/2 streams across pods.
- **How does gRPC handle a `void` / empty parameter in `.proto`?**
  Protobuf does not allow empty parameter signatures; you define and pass an empty message (e.g., `message noParam {}` or Google's built-in `google.protobuf.Empty`).
- **When is REST/JSON still better than gRPC?**
  Public external APIs consumed directly by browsers or third parties, rapid schema prototyping where strict `.proto` compilation/distribution slows iteration, and simple low-throughput CRUD apps.

### Glossary

- **Protocol Buffers (`.proto`):** Google's strongly typed, language-neutral Interface Definition Language (IDL) and binary serialization format.
- **`protoc` / `@grpc/proto-loader`:** Tooling that compiles or loads `.proto` contracts into usable language stubs.
- **Unary / Client-Streaming / Server-Streaming / Bidirectional RPC:** The four gRPC call patterns mapped onto HTTP/2 streams.
- **gRPC-Web:** Browser-compatible subprotocol translated into native HTTP/2 gRPC by an edge proxy like Envoy.
- **Layer 7 gRPC Load Balancing:** Inspecting HTTP/2 frames per RPC call rather than pinning all calls on one TCP socket to a single server.
- **Sidecar Proxy / Service Mesh:** Co-located proxy (e.g., Envoy in Istio/Linkerd) handling mTLS, retries, and gRPC L7 routing outside application code.

---

## 7. References

- [gRPC Official Documentation — Core Concepts & Architecture](https://grpc.io/docs/what-is-grpc/core-concepts/)
- [Protocol Buffers Language Guide (`proto3`)](https://protobuf.dev/programming-guides/proto3/)
- [gRPC-Web & Envoy Proxy Overview](https://grpc.io/docs/platforms/web/basics/)
