# MERN + GenAI Interview Prep Guide (1 Year Experience)

*Revision-focused. Each topic has a short intro; research deeper where you feel weak. Time estimates assume you already know the basics and are cross-checking + learning interview-level depth.*

## Master Timeline (about 6 weeks)

| Phase | Topic | Time | Depth |
| --- | --- | --- | --- |
| 1 | JavaScript (interview-level) | 4 days | Revise |
| 2 | Node.js + Express | 4 days | Revise |
| 3 | React | 5 days | Revise |
| 4 | MongoDB + DB design basics | 5 days | Learn clearly |
| 5 | SQL basics | 4 days | Learn clearly |
| 6 | REST API, Auth, Security, Git, Deployment | 3 days | Revise |
| 7 | Generative AI | 10 days | Learn from scratch |
| 8 | Projects, resume, mock interviews | 5+ days | Practice |

**Daily routine:** 2 hrs concept revision, 1 hr coding/practice problems, 30 min speaking answers out loud. Interviews test explaining, not just knowing.

**What 1-year interviews actually test:** your own project work, fundamentals that explain *why* code behaves a certain way, small coding tasks, basic DB design, and (for GenAI roles) whether you can build an LLM feature end to end. They do **not** expect system design at scale, sharding, or consensus algorithms.

---

## Phase 1: JavaScript (4 days)

**Day 1: Core language behavior**

- **Scope and hoisting**: `var` vs `let` vs `const`, temporal dead zone. Classic question: output of code with `var` inside loops and `setTimeout`.
- **Closures**: a function remembering its outer scope. Use cases: counters, data privacy, memoization, debounce.
- **`this` keyword**: how it changes in regular functions, arrow functions, methods, `call`/`apply`/`bind`, and constructors.
- **Prototype and prototypal inheritance**: prototype chain, `__proto__` vs `prototype`, how ES6 classes sit on top.
- **Type coercion and equality**: <code>==</code> vs <code>===</code>, truthy/falsy, `typeof null`, `NaN`, `[] + {}` style puzzles.
- **Pass by value vs reference**, shallow vs deep copy (`structuredClone`, spread, `JSON.parse(JSON.stringify())` limits).

**Day 2: Async JavaScript (most asked area)**

- **Call stack, Web APIs, task queue, microtask queue, event loop**: be able to draw it.
- **Execution order puzzle**: `console.log`, `setTimeout`, `Promise.then`, `process.nextTick`. Microtasks run before macrotasks.
- **Callbacks, callback hell, Promises, async/await**: error handling with try/catch and `.catch()`.
- **Promise combinators**: `Promise.all`, `allSettled`, `race`, `any`. Know when each fails or resolves.
- **Implement from scratch**: a simple `Promise.all`, a `sleep` function, a retry wrapper.

**Day 3: Functions, objects, modern JS**

- **Higher-order functions**: `map`, `filter`, `reduce` (write `reduce` use cases like grouping, counting, flattening). Implement polyfills for `map`, `filter`, `reduce`, `bind`.
- **Currying, composition, IIFE, pure functions, memoization**.
- **Debounce vs throttle**: definitions and implementation. Very commonly asked.
- **Destructuring, spread/rest, optional chaining (`?.`), nullish coalescing (`??`), template literals**.
- **ES6+ features**: `Map`/`Set`/`WeakMap`, symbols (brief), iterators and generators (brief), modules (`import`/`export` vs CommonJS `require`).
- **Array and object methods** you should use without thinking: `find`, `some`, `every`, `flat`, `Object.entries/keys/values`, `Object.freeze`, `Array.from`.

**Day 4: Browser + coding practice**

- **DOM, event bubbling/capturing, event delegation**, `preventDefault` vs `stopPropagation`.
- **localStorage vs sessionStorage vs cookies**, differences and security notes.
- **Hands-on drills** (solve and explain each): reverse a string, check palindrome, find duplicates, flatten nested array, two-sum, group by key, deep clone, debounce, `Array.prototype.myMap`, remove duplicates from array of objects, anagram check, first non-repeating character.

**Typical interview questions to self-test:** What is a closure and a real use case? Explain the event loop. Difference between `call`, `apply`, `bind`. What happens when you `await` inside a loop vs `Promise.all`? Why is `typeof null` object? What is event delegation?

---

## Phase 2: Node.js + Express (4 days)

**Day 1: Node internals**

- **What Node is**: JavaScript runtime on V8, single-threaded with an event loop, non-blocking I/O. Why it suits I/O-heavy apps and not CPU-heavy ones.
- **Event loop phases**: timers, pending callbacks, poll, check (`setImmediate`), close. `process.nextTick` vs `setImmediate` vs `setTimeout(fn, 0)`.
- **libuv and thread pool** (brief): what runs on the thread pool (fs, crypto, dns).
- **Modules**: CommonJS vs ES modules, `module.exports`, module caching.
- **Core modules**: `fs` (sync vs async), `path`, `os`, `events` (EventEmitter), `http`, `crypto`.

**Day 2: Streams, buffers, scaling**

- **Streams**: readable, writable, duplex, transform; `pipe`; why streams beat reading a whole large file into memory.
- **Buffers**: handling binary data.
- **Cluster vs worker threads vs child processes**: how to use multiple CPU cores, when each applies.
- **Blocking the event loop**: what causes it and how to avoid it.
- **Environment variables, `dotenv`, `process` object, graceful shutdown**.

**Day 3: Express fundamentals**

- **Middleware**: the request pipeline, order matters, `next()`, error-handling middleware (4 args), built-in vs third-party vs custom middleware.
- **Routing**: route params, query strings, `express.Router`, route modularization.
- **Request/response lifecycle**: `req.body`, `req.params`, `req.query`, `res.status().json()`.
- **Useful middleware**: `cors`, `helmet`, `morgan`, `express-rate-limit`, `cookie-parser`, `multer` (file upload).
- **Centralized error handling and async errors**: wrapping async handlers, custom error classes, proper status codes.
- **Project structure**: routes, controllers, services, models, middleware, config.

**Day 4: API design + Node practice**

- **REST principles**: resources, HTTP methods (idempotency of GET/PUT/DELETE vs POST), status codes (200, 201, 204, 400, 401, 403, 404, 409, 500).
- **Validation**: `Joi`, `zod`, or `express-validator`.
- **Pagination, filtering, sorting** in list APIs.
- **File upload, streaming responses, Server-Sent Events** (useful for GenAI streaming later).
- **Hands-on drills**: build a CRUD API with auth, a rate limiter middleware, a logger middleware, file upload endpoint.

**Typical interview questions:** Is Node single-threaded? Explain event loop phases. What is middleware and how does `next()` work? `process.nextTick` vs `setImmediate`. How do you handle errors in Express? What are streams and why use them? How do you scale a Node app? How do you prevent blocking the event loop?

---

## Phase 3: React (5 days)

**Day 1: Core concepts**

- **Virtual DOM, reconciliation, diffing**: how React decides what to update. Keys in lists and why index as key can cause bugs.
- **JSX under the hood**, components, props, **props drilling**, children prop.
- **React Fragments** (`<>...</>` or `<React.Fragment key={...}>`)
- **Controlled vs uncontrolled components**, form handling.
- **Lifting state up**, one-way data flow.
- **Rendering behavior**: what triggers a re-render, how state updates are batched, why state updates are asynchronous.

**Day 2: Hooks (most asked)**

- **`useState`**: functional updates (`setX(prev => ...)`), object/array immutability.
- **`useEffect`**: dependency array behavior, cleanup function, empty array vs no array, infinite loop causes, race conditions with fetch (abort controller).
- **`useRef`**: DOM access and mutable value that doesn't trigger render.
- **`useMemo`, `useCallback`, `React.memo`**: what they do, when they help and when they're pointless.
- **`useContext`**, and its re-render drawback.
- **`useReducer`**: when to prefer over `useState`.
- **Custom hooks**: build `useFetch`, `useDebounce`, `useLocalStorage`.
- **Rules of hooks** and why they exist.

**Day 3: Application patterns**

- **State management**: Context API vs Redux Toolkit (slices, store, thunks) vs Zustand (brief). Know when Context is enough.
- **React Router**: nested routes, protected routes, `useNavigate`, `useParams`.
- **Data fetching**: loading/error states, caching with React Query/TanStack Query (know what problem it solves).
- **Authentication flow on frontend**: storing tokens, protected routes, interceptors with Axios.
- **Forms and validation**: React Hook Form basics.

**Day 4: Performance + advanced**

- **Performance**: code splitting (`React.lazy`, `Suspense`), memoization, list virtualization, avoiding unnecessary renders, bundle size.
- **Error boundaries**, **portals**, **Higher-Order Components vs render props vs hooks**.
- **Lifecycle** of class components mapped to hooks (be able to explain).
- **Rendering strategies**: CSR vs SSR vs SSG (brief; know what Next.js solves).
- **React 18/19 basics**: concurrent rendering idea, `useTransition`, automatic batching.

**Day 5: Practice**

- **Build these in under 30 min each**: todo app, debounced search with API, infinite scroll, pagination table, accordion, tabs, modal, star rating, countdown/timer, form with validation, a chat UI that appends streaming text.

**Typical interview questions:** How does the virtual DOM work? Why are keys important? Difference between `useMemo` and `useCallback`. Why does `useEffect` run twice in dev (StrictMode)? How do you optimize a slow React app? Context vs Redux. How do you handle auth in React? What is a stale closure in hooks?

---

## Phase 4: MongoDB + Database Basics (5 days) — learn clearly

This section is explained more fully because you said DB is your weaker area.

### Day 1: Database fundamentals

- **What a database is**: organized storage you can query, update, and keep consistent. Two families: **SQL (relational)**, which stores data in tables with a fixed schema, and **NoSQL**, which stores data in other shapes. **MongoDB** is a *document database*: data is stored as JSON-like documents (BSON) inside collections.
- **SQL vs MongoDB, in practice**: SQL is best when data is highly related and consistency is critical (payments, orders, inventory). MongoDB is best when data shape varies, changes often, or is read together as one unit (profiles, content, catalogs, logs).
- **Terminology mapping**: table = collection, row = document, column = field, JOIN = `$lookup` or embedding.
- **ACID** (Atomicity, Consistency, Isolation, Durability): guarantees that a transaction is all-or-nothing and keeps data valid. MongoDB supports multi-document transactions but they're used sparingly.
- **CAP theorem and BASE**: know only the one-line idea (a distributed database trades off consistency vs availability during network failure). Don't go deeper unless asked.

### Day 2: MongoDB CRUD and querying

- **CRUD operations**: `insertOne/insertMany`, `find`, `findOne`, `updateOne/updateMany`, `deleteOne/deleteMany`, `findOneAndUpdate`.
- **Query operators**: comparison (`$eq, $gt, $gte, $lt, $in, $nin`), logical (`$and, $or, $not`), element (`$exists`), array (`$all, $elemMatch, $size`).
- **Update operators**: `$set, $unset, $inc, $push, $pull, $addToSet`. Know the difference between replacing a document and updating fields.
- **Projection, sorting, `limit`, `skip`**, and why large `skip` values are slow (cursor-based pagination as the better way).
- **Aggregation pipeline**: data flows through stages. Learn these: `$match`, `$group`, `$project`, `$sort`, `$limit`, `$lookup` (join), `$unwind`, `$count`. Practice questions: total sales per user, top 5 products, orders joined with user info.

### Day 3: Schema design (very commonly asked)

- **Embedding vs referencing**: the core decision.
  - **Embed** when data is read together, belongs to the parent, and is bounded in size (a user's addresses).
  - **Reference** when data is large, shared, or grows without limit (a user's orders, blog comments on a popular post).
- **Relationship patterns**: one-to-one (embed), one-to-few (embed), one-to-many (reference or embed depending on size), many-to-many (arrays of references or a junction collection).
- **The 16 MB document limit** and why unbounded arrays are an anti-pattern.
- **Design for your queries**: in MongoDB, you model data based on how the app reads it, not just on entity relationships.
- **Mongoose (the library you use with Node)**: schemas, models, validation, `required/unique/default`, `populate()` (the Mongoose way of resolving references), virtuals, middleware (`pre`/`post` hooks), lean queries, timestamps.
- **Practice**: design schemas for an e-commerce app (users, products, orders, reviews) and a blog (users, posts, comments) and justify each embed vs reference choice out loud.

### Day 4: Indexing and performance (core topic)

- **What an index is**: a separate sorted structure (usually a B-tree) that lets the database find documents without scanning the whole collection. Analogy: a book's index vs reading every page.
- **Why it matters**: without an index, a query does a **collection scan** (`COLLSCAN`), reading every document. With an index, it does an **index scan** (`IXSCAN`).
- **Index types**:
  - **Single field** index.
  - **Compound index** (multiple fields). **Field order matters** (equality fields first, then sort, then range, known as the ESR rule). A compound index on `{a, b}` also serves queries on `a` alone, but not on `b` alone (prefix rule).
  - **Unique index** (enforces uniqueness, e.g. email).
  - **Text index** (basic text search), **TTL index** (auto-delete documents after time, e.g. sessions/OTP), **multikey** (indexing arrays), **geospatial** (brief mention).
- **`explain()`**: how you check whether a query uses an index. Know the keywords `IXSCAN`, `COLLSCAN`, `nReturned`, `totalDocsExamined`.
- **Trade-off**: indexes speed up reads but slow down writes and use memory/disk, so don't index everything. Index fields you filter, sort, or join on frequently.
- **Practice question**: "This query is slow. What do you do?" Answer: run `explain`, check if it's `COLLSCAN`, add an index matching the filter and sort, re-run `explain`, check selectivity.

### Day 5: Operational concepts (know the idea only)

- **Transactions**: multi-document ACID transactions with sessions. Know when you'd need one (transferring money between accounts).
- **Replication (replica set)**: copies of data on multiple servers for high availability. One primary handles writes, secondaries replicate. Automatic failover.
- **Sharding**: splitting data across servers for horizontal scale. *Know the one-line definition only*; it's rarely asked at 1 year.
- **Data validation**, **connection pooling**, **backups**, **Atlas basics**.
- **Common mistakes to be able to name**: missing indexes, unbounded arrays, over-embedding, N+1 query problem (looping and querying inside a loop instead of using `$lookup`/`populate` or `$in`), storing passwords in plain text.

**Typical interview questions:** SQL vs NoSQL, when MongoDB? Embedding vs referencing. What is an index and how does it speed up queries? What is a compound index and why does order matter? How do you find why a query is slow? What is `populate` and what's its cost? What is aggregation? What is the N+1 problem? What is a replica set?

---

## Phase 5: SQL Basics (4 days) — learn clearly

Use **PostgreSQL or MySQL**; either works. Practice on a free playground (SQLBolt, W3Schools, LeetCode SQL, DB Fiddle).

### Day 1: Fundamentals

- **Relational model**: data lives in tables with rows and columns; a **schema** defines column types.
- **Keys**: **primary key** (uniquely identifies a row), **foreign key** (links to another table's primary key), **unique key**, **composite key**.
- **Data types**: `INT`, `VARCHAR`, `TEXT`, `BOOLEAN`, `DATE/TIMESTAMP`, `DECIMAL`, `JSON` (Postgres).
- **Basic queries**: `SELECT`, `WHERE`, `ORDER BY`, `LIMIT`, `DISTINCT`, `LIKE`, `IN`, `BETWEEN`, `IS NULL`.
- **CRUD**: `INSERT`, `UPDATE`, `DELETE`. **DDL vs DML**: `CREATE/ALTER/DROP` vs data-changing statements. `DELETE` vs `TRUNCATE` vs `DROP`.

### Day 2: Joins and aggregation (most asked)

- **JOINs**: `INNER`, `LEFT`, `RIGHT`, `FULL`, and self join. Be able to explain with a two-table example (users and orders: users with no orders needs a LEFT JOIN).
- **Aggregate functions**: `COUNT, SUM, AVG, MIN, MAX`.
- **`GROUP BY` and `HAVING`**: `WHERE` filters rows before grouping, `HAVING` filters groups after.
- **Subqueries** and **CTEs** (`WITH`), brief.
- **Practice questions**: second highest salary, employees with no department, duplicate emails, top 3 per group, total spend per customer.

### Day 3: Design and normalization

- **Normalization**: organizing tables to reduce duplicate data. **1NF** (atomic values, no repeating groups), **2NF** (no partial dependency on part of a composite key), **3NF** (no non-key column depends on another non-key column). Know them in plain words with one example each.
- **Denormalization**: deliberately duplicating data for read speed.
- **Relationships**: one-to-one, one-to-many, many-to-many (needs a **junction table**).
- **Constraints**: `NOT NULL`, `UNIQUE`, `CHECK`, `DEFAULT`, `ON DELETE CASCADE`.
- **Practice**: draw an ER diagram for e-commerce (users, products, orders, order\_items) with keys.

### Day 4: Indexing, transactions, performance

- **Indexes in SQL**: same idea as MongoDB (B-tree). Create with `CREATE INDEX`. Primary keys are indexed automatically. **Composite indexes** follow the left-prefix rule.
- **`EXPLAIN` / `EXPLAIN ANALYZE`**: seq scan vs index scan.
- **When an index doesn't help**: functions on the column in `WHERE`, leading wildcard `LIKE '%abc'`, tiny tables, low-selectivity columns.
- **Transactions**: `BEGIN`, `COMMIT`, `ROLLBACK`; **ACID** in a SQL context; **isolation levels** (know the names and that they trade consistency for speed); dirty read, non-repeatable read, phantom read in one line each.
- **Views, stored procedures, triggers**: definitions only.
- **SQL with Node**: using `pg`/`mysql2`, an ORM like **Prisma** or **Sequelize**, **parameterized queries** to prevent SQL injection.

**Typical interview questions:** Types of joins. `WHERE` vs `HAVING`. What is normalization? Primary vs foreign key. What is an index and its downside? What is ACID? What is a transaction? SQL vs NoSQL: when to choose which? How do you prevent SQL injection? Write a query for the second highest salary.

---

## Phase 6: Cross-Cutting Backend Topics (3 days)

**Authentication and authorization**

- **JWT**: structure (header, payload, signature), access token vs refresh token, where to store it (httpOnly cookie vs localStorage and the XSS/CSRF trade-offs), expiry and rotation.
- **Sessions vs JWT**, **OAuth/social login** (concept), **RBAC** (role-based access control), password hashing with **bcrypt** (salt, why not plain hash).

**Security basics**

- **XSS, CSRF, SQL/NoSQL injection, CORS**, rate limiting, `helmet`, input validation, HTTPS, secrets in env variables, never trusting client data.

**API and architecture basics**

- REST vs GraphQL (idea), **WebSockets** vs HTTP (real-time chat), caching basics with **Redis** (what it is, cache-aside pattern, TTL), idempotency, pagination types, API versioning, logging.
- **Microservices vs monolith**: one-line trade-offs only.

**Tooling**

- **Git**: branch, merge vs rebase, resolve conflicts, `stash`, `cherry-pick`, pull request flow.
- **Deployment**: environment configs, **Docker basics** (image, container, Dockerfile), CI/CD idea, deploy on Render/Railway/Vercel/AWS basics, **Nginx** as reverse proxy (idea).
- **Testing**: unit vs integration, Jest, Supertest.

**Typical interview questions:** How does JWT auth work end to end? Where would you store the token? What is CORS? How do you secure an Express app? What is Redis used for? Explain Docker briefly. Merge vs rebase.

---

## Phase 7: Generative AI (10 days) — learn from scratch

Goal: be able to **build and explain an LLM-powered feature end to end** using your MERN skills. You don't need to train models. Python is helpful but not mandatory; JS/TypeScript SDKs exist for everything below (OpenAI SDK, Anthropic SDK, LangChain.js, Vercel AI SDK).

### Days 1-2: Foundations (concepts you must explain simply)

- **What is an LLM?** A large neural network trained on huge amounts of text to predict the next token. It generates text by repeatedly predicting what comes next, based on the input you give it.
- **Key terms**:
  - **Token**: a chunk of text (roughly 3/4 of a word). Models read and bill by tokens.
  - **Context window**: the maximum tokens (input + output) a model can handle in one request.
  - **Parameters**: the model's learned weights (size indicator).
  - **Inference**: running the trained model to get an answer. **Training**: the learning phase (not your job).
  - **Temperature**: controls randomness. Low = focused/deterministic, high = creative.
  - **Top-p, max tokens, stop sequences**: other generation controls.
  - **System / user / assistant messages**: the chat message roles. The system prompt sets behavior.
- **Transformers (idea only)**: the architecture behind LLMs; the **attention** mechanism lets the model weigh which words matter to each other.
- **Pre-training vs fine-tuning vs RAG**: pre-training builds general knowledge; fine-tuning adjusts a model for a style or task; RAG gives the model fresh/private data at question time. Interviewers love this comparison.
- **Hallucination**: the model confidently produces wrong or invented information. Know several mitigation methods (RAG, grounding, citations, lower temperature, validation, human review).
- **Limitations**: knowledge cutoff, no access to private data by default, cost, latency, non-determinism.
- **Model families to recognize**: OpenAI GPT, Anthropic Claude, Google Gemini, Meta Llama (open weights), Mistral. Know **closed API models vs open-source models** (and tools like Ollama for running locally, Hugging Face as the model hub).

### Days 3-4: Working with LLM APIs (practical core)

- **Making an API call**: send messages, get a completion. Build it in Node/Express first.
- **Prompt engineering**: clear instructions, role/persona, giving context, **few-shot examples**, **chain-of-thought** (asking the model to reason step by step), specifying output format, delimiters, negative instructions, iterating on prompts.
- **Structured outputs / JSON mode**: forcing the model to return valid JSON matching a schema; validating with `zod`. Essential for connecting LLMs to app logic.
- **Streaming responses**: sending tokens to the UI as they're generated (Server-Sent Events). Know how to show streaming text in React.
- **Tool / function calling**: you describe functions to the model; the model decides when to call one and returns the arguments; *your code* runs it and passes the result back. This is the foundation of agents.
- **Conversation memory**: LLM APIs are stateless; you resend history each time. Know strategies: sliding window, summarization, storing chats in MongoDB, token counting to avoid exceeding context.
- **Practical concerns**: API key security (backend only), rate limits and retries with backoff, timeouts, cost control, caching, error handling, logging prompts and responses, content moderation.

### Days 5-7: RAG (most important GenAI interview topic)

**Problem RAG solves:** LLMs don't know your private/company data and may hallucinate. RAG (Retrieval-Augmented Generation) finds relevant pieces of your documents and gives them to the LLM along with the question so it answers from them.

**The pipeline, step by step (be able to draw it):**

1. **Load documents** (PDFs, web pages, DB records).
2. **Chunking**: split text into smaller pieces. Know chunk size and **overlap** trade-offs (too big = noisy, too small = loses context). Strategies: fixed size, recursive/paragraph-aware, semantic.
3. **Embeddings**: converting text into a list of numbers (a vector) that captures meaning, so similar meanings are close together. Models: OpenAI `text-embedding` models, Cohere, open-source (sentence-transformers).
4. **Vector database**: stores vectors and finds the nearest ones fast. Options: **Pinecone, Chroma, Qdrant, Weaviate, FAISS**, or **pgvector** (Postgres) / **MongoDB Atlas Vector Search** (good to mention since you know these).
5. **Retrieval**: embed the user's question, find the top-k most similar chunks using **similarity search** (cosine similarity is the usual measure).
6. **Augmentation + generation**: put the retrieved chunks in the prompt ("Answer using only this context") and let the LLM answer. Return sources/citations.

**Concepts to add after the basics:**

- **Semantic search vs keyword search**, and **hybrid search** (combine both).
- **Re-ranking**: reordering retrieved results with a stronger model for better relevance.
- **Metadata filtering** (filter by user, date, document type before similarity search).
- **Common RAG failures** and fixes: bad chunking, irrelevant retrieval, missing context, model ignoring context, stale data (re-indexing).
- **Evaluating RAG**: relevance of retrieved chunks, faithfulness (is the answer supported by the context?), answer quality; a simple test set of questions beats no evaluation.
- **RAG vs fine-tuning**: RAG for knowledge that changes or is private; fine-tuning for style, format, or specialized behavior.

### Days 8-9: Agents and orchestration

- **LLM agent**: an LLM that decides *which actions to take* in a loop (think, call a tool, observe the result, repeat) until the task is done.
- **Common patterns**: **ReAct** (reason + act), tool-using agents, multi-step workflows, human-in-the-loop approval for risky actions, multi-agent setups (just know the concept).
- **Frameworks**: **LangChain / LangChain.js** (chains, prompt templates, retrievers, tools), **LangGraph** (stateful agent workflows), **LlamaIndex** (strong for RAG/data), **Vercel AI SDK** (great for React/Next.js streaming). Know that frameworks help but you should also be able to build a simple loop with raw API calls.
- **MCP (Model Context Protocol)**: a standard way to connect LLMs/agents to external tools and data sources. Know what it is and why it matters.
- **Guardrails and safety**: prompt injection (malicious instructions hidden in user or document content), input/output validation, limiting tool permissions, never trusting model output blindly, protecting PII.
- **Cost and latency optimization**: choose smaller models for simple tasks, cache responses, shorten prompts, stream output, batch requests.

### Day 10: Evaluation, production, and ML-literacy basics

- **LLM evaluation**: test sets, comparing prompt versions, LLM-as-judge (idea), human review, monitoring in production (LangSmith/Langfuse tools exist).
- **Fine-tuning concept**: when it's worth it (consistent style/format, specialized domain), LoRA as the cheap method (name only). Usually you try prompting and RAG first.
- **Multimodal models**: models that take images/audio as input or produce them. Basic use cases: image understanding, speech-to-text, text-to-speech.
- **Basic ML vocabulary** (for credibility, one line each): supervised vs unsupervised learning, training vs test data, overfitting, classification vs regression, neural network.
- **Python quick start** (optional but frequently asked): variables, functions, lists/dicts, `pip`, virtual envs, **FastAPI** basics. Many AI teams use Python, so be ready to say "I've built with Node but I've done Python for AI work."

**Typical interview questions:**

- What is an LLM? What are tokens and a context window?
- What is temperature?
- What is the difference between RAG and fine-tuning?
- Explain the RAG pipeline you built. How did you chunk? Which vector DB and why? How did you handle bad retrieval?
- What are embeddings? What is cosine similarity?
- What is hallucination and how do you reduce it?
- What is function/tool calling? How does an agent work?
- How do you get structured JSON reliably from an LLM?
- How do you handle streaming in a Node + React app?
- How would you store chat history and handle context limits?
- What is prompt injection?
- How do you control cost and latency in an LLM app?
- How do you evaluate whether your AI feature works?

---

## Phase 8: Projects, Resume, Mock Interviews (5+ days)

**Projects that carry interviews (build 2-3 and know every decision):**

1. **MERN app with auth, CRUD, and a clean DB schema + indexes** (your main project; be able to explain schema choices, JWT flow, and an optimization you made).
2. **RAG app**: upload documents, chunk, embed, store vectors, chat UI with streaming and source citations. Backend in Node (or FastAPI), React frontend.
3. **Agent / workflow app**: an assistant with 2-3 tools (e.g., query your MongoDB, send an email, search the web) using function calling.

For each project prepare: *why you built it, architecture in 2 minutes, hardest bug, what you'd improve, how you handled errors and cost.* Deploy them and keep GitHub READMEs clean.

**Resume**

- Headline: "Full Stack Developer (MERN) | GenAI".
- Quantify impact ("reduced API response time by 40% by adding indexes").
- List only skills you can answer questions on.

**Mock interview practice**

- Do 3-4 mock interviews (friends, Pramp, or ask Claude to interview you in a chat). Practice answering aloud with structure: *definition, how it works, example, trade-off.*
- Prepare short answers for: "Tell me about yourself", "Explain your project", "Biggest challenge you faced", "Why are you switching?", "Why GenAI?".

---

## Final Checklist

- [ ] Can I explain closures, the event loop, `this`, and promises without notes?
- [ ] Can I explain Node's event loop, middleware, and streams?
- [ ] Can I explain hooks, re-renders, and performance optimization in React?
- [ ] Can I design a MongoDB schema and explain embed vs reference and indexing?
- [ ] Can I write joins, `GROUP BY`/`HAVING`, and explain normalization and indexes in SQL?
- [ ] Can I explain JWT auth and basic security end to end?
- [ ] Can I draw the RAG pipeline and explain each step?
- [ ] Can I explain tool calling, streaming, and how I'd reduce hallucination?
- [ ] Do I have 2-3 deployed projects I can defend in depth?

**Tip:** Where this guide says "know the idea only" (sharding, CAP, microservices, fine-tuning), a one-sentence definition is enough at your level. Spend your time on the items marked as commonly asked.
