# Engineering Notes & Knowledge Vault

A personal **Obsidian vault** and technical knowledge base covering backend engineering, distributed systems, database internals, Go, data structures & algorithms, networking, operating systems, infrastructure, and building LLMs from scratch.

Currently contains **210+ Markdown notes** alongside architecture diagrams, lecture transcripts/visuals, Python implementations, and book summaries.

---

## What's Inside

### Backend, Architecture & System Design

- **[Backend-engineering/](Backend-engineering/)** — Deep dives into:
  - **Communication patterns (`2-Communication-patterns/`):** request-response, async/sync execution, serialization formats, file upload architecture, GraphQL DataLoader, HTTP/3 & QUIC, push vs. polling, SSE, pub-sub, multiplexing, stateful vs. stateless, and sidecar pattern.
  - **Network protocols (`3-Protocol/` & `4 Many ways of HTTPS/`):** protocol properties, OSI model, IP, UDP, TCP, TLS, WebSockets, HTTP, HTTP/2, HTTP/3, gRPC, WebRTC, GraphQL, and HTTPS deployment patterns.
  - **Backend execution patterns (`5 backend execuation pattern/`):** processes and threads, accepting connections, reading/writing socket data, Listener-Acceptor-Reader & server architecture, idempotency & safe retries, and Nagle's Algorithm.
  - **Proxy & Load Balancing (`6-Proxy-and-Load-Balancer/`):** forward vs. reverse proxy, load balancers, API gateways, NGINX, Layer 4 vs. Layer 7 load balancing, and Layer 4 vs. Layer 7 WebSocket proxying.
  - **Node.js:** [Streams Node.js.md](Backend-engineering/Streams%20Node.js.md).
- **[Sys Design/](Sys%20Design/)** — Core architecture and design principles (`Clean Architecture`, `Hexagonal architecture in golang`, `Modular Monolith`, `SOLID`, `Microservices`) plus structured system design notes (`arpit bhayani/` covering caching, database scaling & isolation, load balancers, circuit breakers, leader election, and async messaging).
- **[MessageBrokers/](MessageBrokers/)** — Notes and visual assets on `Kafka`, `Rabbit MQ`, and message broker design patterns.
- **[Softerware Dev Diaries/](Softerware%20Dev%20Diaries/)** — Practical production reliability patterns: [Circuit Breaker](Softerware%20Dev%20Diaries/Circuit%20Breaker.md), [Contract Testing](Softerware%20Dev%20Diaries/Contract%20Testing.md), and [Idempotency Key](Softerware%20Dev%20Diaries/Idempotency%20Key.md).

### Databases & Storage Internals

- **[Database/](Database/)** — ACID properties (`Atomicity`, `Consistency`, `Isolation`, `Durability`, `Eventual_Consistency`), `B-tree` and `B+tree` structures, indexing, partitioning, row vs. column-oriented storage, and chapter notes from *Database Internals* (`Storage Engine`, `B-Tree`, `File Formats`).
- **[Database(CMU-lecture-wise)/](Database%28CMU-lecture-wise%29/)** — Lecture-by-lecture notes for *CMU Intro to Database Systems* (`#01 - Relational Model & Algebra`, `#02 - Modern SQL`, `#03 - Database Storage`, `#04 - Buffer Pool`).
- **[Postgres/](Postgres/)** — PostgreSQL fundamentals, query exercises, join references, and using Postgres with Go.
- **[drizzle/](drizzle/)** — Notes on Drizzle ORM.

### Languages, DSA & Books

- **[Golang/](Golang/)** — Go internals and networking: HTTP in Go, servers, streams, cryptography, networking concepts, and practice questions.
- **[Network in GO--Book/](Network%20in%20GO--Book/)** — Book notes on networked systems and reliable TCP data streams in Go.
- **[DSA(NeelPatel)/](DSA%28NeelPatel%29/)** — Personal DSA track in JavaScript (`JS for DSA`, `Time&Space_Complexity`, `Loops`, `Sorting`, `HashMap`, plus question logs and timesheets).
- **[DSA(Mohit)/](DSA%28Mohit%29/)** — Comprehensive DSA topic reference in Python (`Array`, `BinarySearch`, `Bit Manipulation`, `Graphs`, `Linked List`, `Recursion`, `Sorting`, `Stack`, `Strings`, `Tree`, `Two Pointer`, `TLE`).
- **[books/](books/)** — Technical book notes covering *Beyond Effective Go*, *Concurrency*, *Efficient Go*, *Event-Driven Architecture*, *GitOps*, *Go Testing*, *Let's Go Further*, and *DSA*.

### Systems, Networking & Infrastructure

- **[networking/](networking/)** — Concurrency & networking, OSI model, and WebRTC.
- **[OS/](OS/)** — Operating system process internals (`Program vs Process`, execution, stack memory, data section, heap memory, and practical memory demos).
- **[docker/](docker/)** — Containerization concepts and architecture visuals.
- **[kubernetes/](kubernetes/)** — Kubernetes core concepts, nodes, and pods.
- **[nginx/](nginx/)** — Reverse proxy and web server configuration notes.

### Frontend, AI & Tooling

- **[How-to-Build-Your-Own-LLM/](How-to-Build-Your-Own-LLM/)** — Organized into four main sections:
  - **[AI-Agents-and-Roadmaps/](How-to-Build-Your-Own-LLM/AI-Agents-and-Roadmaps/)** — Complete roadmap ([0.LLM-and-AI-Agents-Roadmap.md](How-to-Build-Your-Own-LLM/AI-Agents-and-Roadmaps/1-LLM-and-AI-Agents-Roadmap/0.LLM-and-AI-Agents-Roadmap.md)), [1.Universal-AI-Agent-Blueprint.md](How-to-Build-Your-Own-LLM/AI-Agents-and-Roadmaps/2-Universal-AI-Agent-Blueprint/1.Universal-AI-Agent-Blueprint.md), and [Company-AI-Agent-8-Phase-Blueprint.md](How-to-Build-Your-Own-LLM/AI-Agents-and-Roadmaps/3-Company-AI-Agent-8-Phase-Blueprint/Company-AI-Agent-8-Phase-Blueprint.md).
  - **[LLM-From-Scratch-Series/](How-to-Build-Your-Own-LLM/LLM-From-Scratch-Series/)** — The reference book + **Lectures 1–8** following Vizuara / Sebastian Raschka (from LLM basics and Transformers/Attention to GPT-3, tokenizers, Byte Pair Encoding, and a tested `minitokenizer` package).
  - **[Andrej Karpathy/](How-to-Build-Your-Own-LLM/Andrej%20Karpathy/)** — *Deep Dive into LLMs like ChatGPT*.
  - **[Open-Models-and-LLMs-Technical-Guide/](How-to-Build-Your-Own-LLM/Open-Models-and-LLMs-Technical-Guide/)** — Complete technical & Node.js guide.
- **[Notes-Yug/](Notes-Yug/)** — Organized JavaScript fundamentals, Node.js architecture, frontend/database topics, MERN + GenAI interview prep, and additional LLM/GPT notes.
- **[react/](react/)** — React internals (`How React works`) and patterns (`Debounce`).
- **[vim/](vim/)** — Vim tips and substitute commands.
- **[Roadmaps & Trackers/](Roadmaps%20&%20Trackers/)** — Reading lists, videos to watch, pending topics, 3-month goals, and scratch trackers.

---

## Suggested Study Paths (Cross-Vault Connections)

Many topics in this vault reinforce each other across folders. A few high-leverage paths through the material:

```
1. End-to-End Request Lifecycle
   Backend-engineering/3-Protocol (OSI, IP, TCP, TLS, HTTP, WebSockets)
     ──► Backend-engineering/5 backend execuation pattern (Listener/Acceptor/Reader, Nagle, Idempotency)
       ──► Backend-engineering/6-Proxy-and-Load-Balancer (Reverse Proxy, NGINX, L4 vs L7, WebSockets)
         ──► Backend-engineering/2-Communication-patterns (HTTP/3, Push/Poll, SSE, Sidecar)
           ──► Softerware Dev Diaries/ (Idempotency Key, Circuit Breaker)
             ──► MessageBrokers/ (Kafka, RabbitMQ)
               ──► Database/ (ACID, Buffer Pool, B+Trees)

2. Systems & Go Mastery
   OS/Process (Stack, Heap, Data Section)
     ──► Golang/ + Network in GO--Book/ (TCP Streams, Servers, Concurrency)
       ──► Sys Design/Hexagonal architecture in golang.md
         ──► books/ (Concurrency, Go Testing, Let's Go Further)

3. Database Internals Deep Dive
   Database(CMU-lecture-wise)/ (#01–#04)
     ──► Database/Database Internal Book version/ (Storage Engine, B-Tree, File Formats)
       ──► Database/ACID/ + Postgres/
```

---

## Vault Setup & Notes

### Obsidian Configuration

This vault uses community plugins configured under `.obsidian/`, including:
- `obsidian-git` for automated periodic vault backups on `main`
- `dataview` for structured note querying
- `codeblock-customizer` and `obsidian-style-settings` for code readability
- `pdf-plus` for working alongside reference PDFs and books

### Cross-Platform & Diagram Conventions

- **Windows-safe paths:** Avoid reserved characters like `:` in folder or file names (use ` - ` instead) so `git pull` / `git checkout` works smoothly across macOS, Linux, and Windows.
- **Mermaid diagrams:** When writing Mermaid sequence or flow diagrams for Obsidian Dark Theme, avoid hardcoding bright `rect rgb(...)` backgrounds, quote labels containing JSON/braces/quotes, and avoid unescaped colons or semicolons inside `Note over` text.
- **Small repo cleanup ideas (optional):** Whenever you want to tidy up naming consistency, `Softerware Dev Diaries` has a small typo (`Softerware` → `Software`), and `kubernetes/kuberntes.js.js` has a double `.js` extension and typo — both are harmless right now, just worth noting before adding many internal wikilinks to them.
