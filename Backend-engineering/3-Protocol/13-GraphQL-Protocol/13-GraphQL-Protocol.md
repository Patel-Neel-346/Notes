---
title: GraphQL Internals — AST Parsing, Schema Validation, Execution Engine & REST Comparison
tags:
  - backend-engineering
  - networking
  - graphql
  - ast
  - resolvers
  - dataloader
  - n+1
  - rest-vs-graphql
type: technical-note
status: active
source: GraphQL Official Spec, GraphQL-over-HTTP & Backend Engineering Internals Study Guide
related:
  - "[[Backend-engineering/2-Communication-patterns/5-GraphQL/1.GraphQL-DataLoader|GraphQL DataLoader (N+1)]]"
  - "[[Backend-engineering/3-Protocol/8-HTTP-Protocol/8-HTTP-Protocol|8. HTTP/1.1 Protocol]]"
  - "[[Backend-engineering/3-Protocol/9-HTTP2-Protocol/9-HTTP2-Protocol|9. HTTP/2 Protocol]]"
  - "[[Backend-engineering/3-Protocol/12-WebRTC-Protocol/12-WebRTC-Protocol|12. WebRTC Protocol]]"
  - "[[Backend-engineering/2-Communication-patterns/1-Request-Response/1.Request-Response|Request-Response Pattern]]"
---

# 🧬 GraphQL Internals — Parsing, Validation, Execution Engine & REST Comparison

**GraphQL** is an API query language and typed runtime execution engine. Instead of exposing fixed URL endpoints that return fixed JSON shapes like REST (`/users`, `/users/:id/posts`), GraphQL normally exposes a single endpoint (`/graphql`), receives a GraphQL operation document, **parses it into an AST, validates it against a typed schema, recursively walks field resolvers, and returns JSON mirroring the exact requested shape**.

### Quick Mental Model

- **The 1-sentence core loop:** The frontend sends a GraphQL document + variables → the backend authenticates the request → parses the query into an **AST** → statically validates the AST against the **Schema** → recursively executes **resolvers** down nested objects/lists → coerces scalars → returns `{ data, errors }` matching the requested field tree.
- **Queries run concurrently; Mutations run serially:** Root `Query` fields execute in parallel, while root `Mutation` fields execute strictly one after another so side effects remain deterministic.
- **N+1 moves inside the server:** Because each nested field runs its own resolver, lists of objects easily trigger $1 + N$ database calls unless batched per request with **DataLoader**.

### Topics Covered

- **§1.** Core Idea, Schema Contract (`SDL`) & Operation Types (`query`, `mutation`, `subscription`)
- **§2.** The Wire Request (`HTTP POST /graphql`), Auth Context, Variables, Fragments & Aliases
- **§3.** End-to-End Backend Processing Pipeline (Architecture Diagram)
- **§4.** Parsing & Validation Phases in Detail (Lexer, AST Tree & Schema Validation Rules)
- **§5.** Inside Resolvers & How the Execution Engine Handles Nested Fields, Lists & Null Bubbling
- **§6.** Mutation Execution Flow
- **§7.** Deep Comparison — REST vs. GraphQL Internal Execution (Payloads, Over-Fetching, N+1 & Performance)
- **§8.** Interview Cheat Sheet & Glossary

---

## 1. Core Idea & Backend Schema Contract

In GraphQL, the client explicitly declares the data shape it wants rather than relying on server-hardcoded endpoint payloads:

```text
Frontend ──HTTP POST /graphql──► GraphQL Server ──resolvers──► Database / Services
Frontend ◄──JSON response──────── GraphQL Server ◄──typed data── Database / Services
```

### The Three Operation Types
- **`query`:** Conventionally read-only; root fields may execute concurrently.
- **`mutation`:** Performs side effects (create/update/delete); top-level mutation fields must execute **serially** in order, and mutations must travel over HTTP `POST` (never `GET`).
- **`subscription`:** Long-lived real-time event stream (typically delivered over WebSockets or SSE).

### Schema (`SDL` — Schema Definition Language)
GraphQL cannot parse, validate, or execute any operation without a strongly typed schema:

```graphql
type User {
  id: ID!
  name: String!
  email: String!
  posts(limit: Int = 10): [Post!]!
}

type Post {
  id: ID!
  title: String!
  content: String!
  author: User!
}

type Query {
  user(id: ID!): User
  posts(limit: Int = 10): [Post!]!
}

type Mutation {
  createPost(input: CreatePostInput!): Post!
}

input CreatePostInput {
  title: String!
  content: String!
}
```

- **`ID!`, `String!`, `Post!`:** Non-nullable types — returning `null` violates the schema contract and triggers null-bubbling (§5.4).
- **`[Post!]!`:** The field itself must return a non-null list, and no element inside that list may be `null`.
- **`Query` / `Mutation`:** Root entry-point types.
- **`input CreatePostInput`:** Structured input object type used as arguments (unlike `type`, `input` fields cannot have arguments or resolvers and cannot use object, interface or union types; an input may reference itself only through a nullable or list field).

---

## 2. What the Frontend Sends & What the Backend Receives

Suppose the frontend writes this operation using **variables** (instead of brittle inline string interpolation, enabling query reuse and persisted-query caching):

```graphql
query GetUser($userId: ID!) {
  user(id: $userId) {
    id
    name
    email
    posts(limit: 2) {
      id
      title
    }
  }
}
```

### HTTP Wire Request (`POST /graphql`)
```http
POST /graphql HTTP/1.1
Content-Type: application/json
Authorization: Bearer <token>

{
  "query": "query GetUser($userId: ID!) { user(id: $userId) { id name email posts(limit: 2) { id title } } }",
  "variables": { "userId": "42" },
  "operationName": "GetUser"
}
```

- **`query`:** Required GraphQL document string — **even when the document is a `mutation`!** The JSON key is always named `"query"` because it carries the GraphQL document.
- **`variables`:** Optional JSON dictionary supplying dynamic values bound to `$variable` declarations.
- **`operationName`:** Optional if only 1 operation exists in the document; required when a document defines multiple named operations.
- **`extensions`:** Optional implementation-specific metadata (e.g., Persisted Query hashes, tracing flags).

### Building Request `context` on the Backend
Alongside the JSON body, the backend receives standard HTTP metadata (`Authorization` header, cookies, client IP). **Authentication usually happens in HTTP middleware before GraphQL runs** — populating a per-request `context` object (`{ user, db, loaders }`). **Field-level authorization** runs later *inside* individual resolvers during execution.

### Fragments, Aliases & Persisted Documents
- **Fragments:** Reusable field selections expanded during execution:
  ```graphql
  fragment PostFields on Post { id title content }
  query { posts(limit: 5) { ...PostFields } }
  ```
- **Aliases:** Request the same field twice with different arguments in one query without JSON key collisions:
  ```graphql
  query {
    firstUser: user(id: "42") { name }
    secondUser: user(id: "99") { name }
  }
  ```
- **Persisted Documents (APQ / Trusted Documents):** Clients send a query hash/ID instead of the raw multi-KB query string — shrinking payloads and enabling CDN `GET` caching. The two differ on security: **APQ** registers any new query the client sends, so it blocks nothing; **Trusted Documents** (a build-time allowlist) reject unapproved queries in production.

---

## 3. End-to-End Backend Processing Pipeline

```mermaid
flowchart TD
    REQ["1. HTTP POST /graphql\n(query + variables + headers)"] --> AUTH["2. Auth Middleware\nVerify JWT/session -> build request context"]
    AUTH --> LEX["3. Parse Phase\nLexer (tokens) + Parser -> AST"]
    LEX -->|"Syntax Error"| ERR_SYN["Return JSON { errors }\n(No execution)"]
    LEX --> VAL["4. Validation Phase\nCheck AST against Typed Schema"]
    VAL -->|"Validation Failed"| ERR_VAL["Return JSON { errors }\n(No data field, zero DB hits)"]
    VAL --> EXEC["5. Execution Engine\nCoerce variables + CollectFields + Run Root Resolvers"]
    EXEC --> TREE["6. Recursive Nested Resolution\nWalk child fields & lists until Scalar/Enum leaves"]
    TREE --> COERCE["7. Scalar Coercion & Null Handling\nShape JSON response matching query keys/aliases"]
    COERCE --> RESP["8. HTTP JSON Response\n{ data, errors? }"]
```

---

## 4. Parsing & Validation Phases in Detail

Before GraphQL ever touches a database or calls a single resolver, it runs two strict static analysis stages.

### 4.1 Phase A — Lexical Analysis & AST Parsing (`parse()`)

1. **Lexer (Tokenizer):** Scans raw GraphQL characters and emits typed tokens (`NAME`, `PUNCTUATOR` like `{` `}` `(` `:` `$` `!`, `INT`, `FLOAT`, `STRING`) while ignoring whitespace and commas (commas are insignificant whitespace in GraphQL!).
2. **Parser:** Consumes the token stream and constructs a hierarchical **AST (Abstract Syntax Tree)**.

For `query GetUser($userId: ID!) { user(id: $userId) { id name posts(limit: 2) { title } } }`, the parsed AST looks like this:

```text
DocumentNode
└── OperationDefinitionNode (operation: "query", name: "GetUser")
    ├── VariableDefinitionNode ($userId : NonNullType(NamedType("ID")))
    └── SelectionSetNode
        └── FieldNode (name: "user")
            ├── ArgumentNode (name: "id", value: VariableNode("userId"))
            └── SelectionSetNode
                ├── FieldNode (name: "id")
                ├── FieldNode (name: "name")
                └── FieldNode (name: "posts")
                    ├── ArgumentNode (name: "limit", value: IntValueNode("2"))
                    └── SelectionSetNode
                        └── FieldNode (name: "title")
```

- **What Parsing catches:** Missing closing braces `}`, unclosed strings, invalid punctuation, malformed variable syntax.
- **What Parsing does NOT check:** Whether `User`, `posts`, or `mobileNumber` actually exist on your server — the parser knows *only* GraphQL syntax, not your schema!

### 4.2 Phase B — Static Schema Validation (`validate()`)

Now the validation engine walks the AST **alongside the compiled GraphQL Schema** (`TypeInfo` visitor pattern) running dozens of spec rules before any code executes:

- **Field & Type Existence (`FieldsOnCorrectType`, `KnownTypeNames`):** Does `user` exist on root `Query`? Does `User` actually have `name` and `posts`? Does `Post` have `title`?
  - Example rejection: `query { user(id: "42") { name mobileNumber } }` → rejected immediately (`Cannot query field "mobileNumber" on type "User"`) **without running `Query.user` or hitting the database**.
- **Argument & Variable Checks (`KnownArgumentNames`, `ProvidedRequiredArguments`, `ValuesOfCorrectType`):** Does `user` accept `id: ID!`? Are all non-null arguments provided? Is `$userId` declared as an input type (`ID!`) compatible with the argument type (`VariablesInAllowedPosition`)?
- **Selection Leaf Rules (`ScalarLeafs`):** Scalar fields (`name`, `title`) cannot have `{ ... }` sub-selections; Object/List fields (`user`, `posts`) *must* have a `{ ... }` selection set.
- **Fragment Rules (`NoFragmentCycles`, `NoUnusedFragments`, `FragmentsOnCompositeTypes`):** Fragments cannot recurse cyclically (`A → B → A`) and must match compatible types.
- **Operation Rules (`UniqueOperationNames`, `LoneAnonymousOperation`):** Multiple operations in one document must each have unique names.

**Result on validation failure:** Execution is aborted completely; the server returns `{ "errors": [ ... ] }` with **no `data` key**.

---

## 5. Under the Hood: Resolvers & How the Execution Engine Handles Nested Fields

Once valid, the execution engine (`execute()`) coerces variable values (validating `$userId = "42"` against `ID!`) and evaluates the AST recursively.

### 5.1 What a Resolver Actually Is (4-Argument Signature)
Every field in the schema is backed by a resolver function (or falls back to GraphQL's built-in **default field resolver**):

```javascript
function fieldResolver(parent, args, context, info) {
  return resolvedValue;
}
```

- **`parent` (spec calls it `obj` / `source`):** The return value produced by the **parent field's resolver**. For top-level `Query.user`, `parent` is `rootValue` (usually `undefined`). For `User.posts`, `parent` is the exact `User` object returned by `Query.user`!
- **`args`:** Object of coerced arguments for this specific field (e.g., `{ id: "42" }` for `user`, `{ limit: 2 }` for `posts` — defaults applied automatically if omitted).
- **`context`:** Shared per-request container passed down to *every* resolver in the tree (`{ user, db, userLoader }`).
- **`info` (`GraphQLResolveInfo`):** Full runtime reflection object containing the AST `fieldNodes`, current `path` (`["user", "posts", 0, "title"]`), `returnType`, `parentType`, and `schema`. ORMs and GraphQL compilers inspect `info.fieldNodes` to perform lookahead SQL column projection (selecting *only* `id, name` from SQL if the client didn't ask for `email`).

### 5.2 Default Resolver vs. Custom Resolvers
You do **not** have to write boilerplate resolvers for simple scalar properties like `User.id` or `User.name`:

```javascript
const resolvers = {
  Query: {
    user: async (_parent, args, context) => {
      return context.db.user.findUnique({ where: { id: args.id } });
    },
  },
  User: {
    // Custom resolver needed because posts live in another table / require args.limit
    posts: async (parent, args, context) => {
      return context.db.post.findMany({
        where: { authorId: parent.id },
        take: args.limit,
      });
    },
    // id, name, email automatically use GraphQL's default resolver:
    // (parent) => parent[info.fieldName]
  },
};
```

### 5.3 How the Execution Engine Walks Nested Fields & Lists

Under the hood, the GraphQL spec executes three recursive functions (`ExecuteSelectionSet` → `ExecuteField` → `CompleteValue`):

```mermaid
sequenceDiagram
    participant Engine as Execution Engine
    participant QUser as Query.user Resolver
    participant DB as Database / DataLoader
    participant UPosts as User.posts Resolver

    Engine->>QUser: Call Query.user(root, { id: "42" }, ctx, info)
    QUser->>DB: SELECT * FROM users WHERE id = 42
    DB-->>QUser: { id: "42", name: "Aarav", email: "..." }
    QUser-->>Engine: Returns User object (becomes parent for User fields)

    par Resolve selected fields on User concurrently
        Engine->>Engine: Default resolver User.id(parent) -> "42"
    and
        Engine->>Engine: Default resolver User.name(parent) -> "Aarav"
    and
        Engine->>UPosts: Call User.posts(parent, { limit: 2 }, ctx, info)
        UPosts->>DB: SELECT * FROM posts WHERE author_id = 42 LIMIT 2
        DB-->>UPosts: [Post#101, Post#102]
        UPosts-->>Engine: Returns List of 2 Posts
    end

    par CompleteValue iterates List items concurrently
        Engine->>Engine: Resolve Post#101 { id: "101", title: "..." }
    and
        Engine->>Engine: Resolve Post#102 { id: "102", title: "..." }
    end

    Engine-->>Engine: Coerce scalars -> assemble { data: { user: ... } }
```

Step-by-step mechanics inside the engine:
1. **`CollectFields`:** Walks the current `SelectionSet`, merges any inline/named **fragments**, checks `@include` / `@skip` directives, and groups fields by response key (or **alias**).
2. **`ExecuteSelectionSet`:**
   - For **`Query`**, schedules all collected root fields concurrently (`Promise.all`).
   - For **`Mutation`**, awaits each root field strictly one-by-one (`for ... await`) so side effects never race — though once a mutation field returns an object (e.g., `createPost` returns `Post`), its *nested* sub-fields (`author { id name }`) resolve concurrently just like normal reads!
3. **`ExecuteField` → `CompleteValue(fieldType, result)`:**
   - **If `result` is an `Object` type (`User`):** Recursively invokes `ExecuteSelectionSet` on the child selection set with `result` passed as the new **`parent`**.
   - **If `fieldType` is a `List` (`[Post!]!`):** Loops over every element in the array and calls `CompleteValue` on each element in parallel, spawning independent nested resolver branches per list item!
   - **If `fieldType` is a `Scalar` or `Enum` (`String`, `Int`, `ID`):** Runs **Scalar Coercion** (`serialize` to guarantee `"42"` is a valid `String`/`ID`, or reject malformed data) — recursion stops here for that leaf.

### 5.4 Null Bubbling & Partial Success
If a field resolver throws an error (e.g., unauthorized access) or returns `null` for a Non-Null field:
- GraphQL records the error + exact **`path`** (e.g., `["user", "posts"]`) in the top-level `"errors"` array. (Returning `null` from a *nullable* field is perfectly normal and records no error.)
- **If the field is nullable** (imagine `posts: [Post!]`; note the schema in §1 declares `[Post!]!`), GraphQL simply sets `"posts": null` and keeps returning sibling fields (`id`, `name`) — **Partial Success**:
  ```json
  {
    "data": {
      "user": { "id": "42", "name": "Aarav Sharma", "posts": null }
    },
    "errors": [
      { "message": "Not authorized to view posts", "path": ["user", "posts"] }
    ]
  }
  ```
- **If the field is Non-Null (`!`):** Returning `null` is illegal for that field, so **`null` bubbles upward** to the nearest parent field that *is* nullable (if even the root field is non-null, the entire `"data"` becomes `null`). With the §1 schema (`posts: [Post!]!`), the same error would make `user` itself `null`: `{ "data": { "user": null }, "errors": [...] }`.

---

## 6. Mutation Flow Recap

1. Client sends `POST /graphql` with `"query": "mutation CreatePost($input: CreatePostInput!) { ... }"`, `"variables": { "input": { ... } }`, and `"operationName": "CreatePost"`.
2. Auth middleware verifies the token and sets `context.user`.
3. Engine parses + validates `CreatePostInput!` fields against the schema.
4. `Mutation.createPost` verifies `context.user`, writes to the DB, returns the created `Post`, and the engine recursively resolves `author { id name }` before returning `{ "data": { "createPost": ... } }`.

---

## 7. REST vs. GraphQL Internal Execution Comparison

Understanding how both execute under the hood explains why teams pick one or the other:

### 7.1 Payload Shapes, Over-Fetching & Under-Fetching
- **REST Execution:** Each URL (`/users/42`, `/users/42/posts`) maps to a controller returning a **server-defined fixed payload**.
  - *Over-fetching:* Mobile screens needing only `user.name` still receive 25 unused fields (`bio`, `settings`, `createdAt`) serialized over JSON.
  - *Under-fetching:* Loading a user + their posts + post comments requires 2–3 sequential HTTP round trips (unless you write custom BFF endpoints like `/user-dashboard`).
- **GraphQL Execution:** A single `POST /graphql` request carries the client's field selection tree, returning **only the requested fields** across multiple related entities in 1 network round trip — trading client flexibility for server-side execution complexity.

### 7.2 Routing vs. AST + Validation + Resolver Tree Overhead
- **REST Internal Path:** Match URL route (`/users/:id`) → run controller → execute 1–2 optimized SQL queries → `JSON.stringify` response. Minimal CPU overhead.
- **GraphQL Internal Path:** Every uncached request pays **Lexer + AST parsing + recursive Schema Validation + per-field Promise/resolver dispatch + Scalar Coercion**.
  - **Security risk unique to GraphQL:** Because clients construct arbitrary nested queries (`user { posts { author { posts { author ... } } } }`), a malicious deep query can DoS the server CPU/DB unless you enforce **Query Depth Limiting**, **Query Complexity/Cost Analysis**, or **Trusted Documents** (plus list pagination limits and timeouts). Many teams also disable **introspection** (the built-in query that reveals the whole schema) on public production APIs.

### 7.3 The N+1 Query Problem & Resolver Performance

For a feed requesting 10 posts and each post's author (`query { posts(limit: 10) { id title author { name } } }`):

- **REST Controller Approach:** Runs a single SQL `JOIN` or ORM `include: { author: true }` inside the controller → **1 database query total** with a `JOIN` (some ORMs run 2), deterministic latency.
- **Naive GraphQL Resolver Approach:**
  1. `Query.posts` executes `SELECT * FROM posts LIMIT 10` (**1 query**).
  2. Engine iterates 10 posts and calls `Post.author(post)` **10 separate times** → `SELECT * FROM users WHERE id = ?` (**10 queries**).
  3. **Total = 11 queries ($1 + N$)!** For 100 posts with nested comments and authors, one query explodes into hundreds of SQL round trips.
- **DataLoader Solution (Batching + Per-Request Memoization):**
  ```javascript
  // Call this once per request: context = { db, userLoader: createUserLoader(db) }
  const createUserLoader = (db) =>
    new DataLoader(async (userIds) => {
      const users = await db.user.findMany({
        where: { id: { in: userIds } },
      });
      // MUST return results in the exact same order & length as userIds
      return userIds.map((id) => users.find((u) => u.id === id) || null);
    });

  const resolvers = {
    Post: {
      author: (parent, _args, context) => context.userLoader.load(parent.authorId),
    },
  };
  ```
  - **How DataLoader batches across separate resolvers:** Because the execution engine resolves all 10 `Post.author` calls in the **same event-loop tick** (`Promise.all`), `userLoader.load(...)` queues all 10 IDs (`[7, 3, 7, ...]`), deduplicates them, and fires **one single batched `WHERE id IN (...)` query** at tick end — dropping 11 queries down to **2**! *(Create a fresh `DataLoader` inside `context` per request so cached users never leak across authenticated users/tenants.)*

### 7.4 HTTP Caching & Error Semantics
- **REST:** `GET /users/42` has a unique URL, letting browsers, Nginx, and CDNs cache responses natively via `Cache-Control` and `ETag`, and uses HTTP status codes (`200`, `404`, `403`, `500`) directly.
- **GraphQL:** Sends operations inside `POST /graphql` bodies by default, bypassing URL-based HTTP/CDN caches unless you adopt **Automated Persisted Queries (APQ)** over `GET /graphql?extensions=...`. Errors during execution often still return HTTP `200 OK` with `{ data, errors }` (partial success), requiring client libraries to inspect `errors[]`. (The GraphQL-over-HTTP draft does use `4xx` for requests that fail to parse or validate when the response type is `application/graphql-response+json`.)

---

## 8. Interview Cheat Sheet & Glossary

### High-Frequency Interview Questions

- **Walk through what happens inside a GraphQL server when `POST /graphql` arrives.**
  Auth middleware verifies the caller and constructs `context` → **Parser** turns the query string into an **AST** → **Validator** checks the AST against the typed **Schema** (aborting with `{ errors }` before DB access if invalid) → **Execution Engine** calls root resolvers concurrently (`Query`) or serially (`Mutation`), recursively walks nested objects/lists, and coerces scalars into JSON matching the query keys/aliases.
- **Why does `Mutation` run top-level fields serially while `Query` runs concurrently?**
  `Query` fields are read-only and safe to evaluate in parallel (`Promise.all`). `Mutation` fields modify state (e.g., `createPost` followed by `publishPost` or `debit` then `credit`), so serial execution guarantees deterministic ordering.
- **How does GraphQL resolve a list field like `posts { title author { name } }` under the hood?**
  `Query.user` returns the user → `User.posts` returns `[Post1, Post2, ...]` → `CompleteValue` iterates the list and concurrently triggers `ExecuteSelectionSet` on every `Post` item, running `Post.title` (default resolver) and `Post.author` (custom/DataLoader resolver) per item.
- **Why does the N+1 problem happen in GraphQL, and how does `DataLoader` fix it?**
  Because resolvers are isolated per field, `Post.author` runs once per post returned by `Query.posts`. `DataLoader` collects all `.load(id)` keys queued during one event-loop tick, deduplicates them, fires **one** batch query (`WHERE id IN (...)`), and caches results for that single request's lifetime.
- **What is the difference between a validation error and a resolver execution error?**
  A **validation error** happens *before* any resolver runs (unknown field, wrong argument type) and returns `{ errors }` with **no `data`**. A **resolver execution error** happens *during* execution (e.g., unauthorized on one nested field) and produces **partial success** (`{ data: { ..., posts: null }, errors: [...] }`) unless non-null bubbling wipes out the parent.

### Glossary

- **AST (Abstract Syntax Tree):** Tree representation of a parsed GraphQL query produced before validation/execution.
- **SDL (Schema Definition Language):** Declarative syntax defining GraphQL object types, inputs, queries, mutations, and nullability (`!`).
- **Resolver:** Function `(parent, args, context, info)` responsible for producing the value of one schema field.
- **`GraphQLResolveInfo` (`info`):** Metadata passed to every resolver describing the current AST selection, path, and return type.
- **Scalar Coercion:** Validating/converting resolver return values into schema leaf types (`String`, `Int`, `Boolean`, `ID`, `Enum`).
- **Null Bubbling:** Propagation of a `null` error from a non-nullable (`!`) field upward to the nearest nullable ancestor.
- **DataLoader:** Per-request utility providing single-tick batching and request-scoped caching to eliminate N+1 queries.
- **APQ / Persisted Queries:** Mapping query strings to short hashes/IDs for smaller payloads and `GET` CDN caching. Only a pre-approved allowlist (**Trusted Documents**) adds security.

---

## 9. References

- [GraphQL Official Docs — Execution & Resolvers](https://graphql.org/learn/execution/)
- [GraphQL Official Docs — Serving Over HTTP](https://graphql.org/learn/serving-over-http/)
- [GraphQL-over-HTTP Specification (Draft)](https://http-spec.graphql.org/draft/)
- [The Guild — The Anatomy of a GraphQL Request](https://the-guild.dev/graphql/hive/blog/the-anatomy-of-a-graphql-request)
