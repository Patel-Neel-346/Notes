---
title: Backend Execution Patterns — Part 1
tags:
  - backend-engineering
  - operating-systems
  - concurrency
  - processes
  - threads
  - nodejs
  - golang
  - performance
type: technical-note
status: active
source:
  - 1. Backend Execution Patterns Intro.vtt
  - 2. The Process and The Thread and how they compete for CPU time.vtt
related:
  - "[[1-Program vs Process|Program vs Process]]"
  - "[[02-process-execution|Process Execution]]"
  - "[[03-stack-memory|Stack Memory]]"
  - "[[05-heap-memory|Heap Memory]]"
  - "[[5-TCP-Protocol|TCP Protocol]]"
  - "[[1.Many-Ways-of-HTTPS|Many Ways of HTTPS]]"
---

# ⚙️ Backend Execution Patterns — Part 1

**Processes, Threads, Memory, CPU Scheduling, Concurrency, and Backend Runtime Models**

- **Study source:**
  - `1. Backend Execution Patterns Intro.vtt`
  - `2. The Process and The Thread and how they compete for CPU time.vtt`
- **Purpose:** Understand what happens underneath a backend application: how the operating system starts it, how processes and threads use memory, how the CPU schedules work, why concurrency creates contention, and how runtimes such as Node.js and Go execute tasks.
- **How to read this note:** Sections marked **Lecture concept** summarize the supplied videos. Sections marked **Deeper explanation** expand the ideas with operating-system and backend knowledge so the mental model is accurate and useful in real projects.
- **OS Foundations:** See [[1-Program vs Process|Program vs Process]], [[02-process-execution|Process Execution]], [[03-stack-memory|Stack Memory]], and [[05-heap-memory|Heap Memory]].

---

## 📑 Table of Contents

1. [[#1. Why backend execution patterns matter|Why backend execution patterns matter]]
2. [[#2. The big picture: from starting a server to handling a request|The big picture: from starting a server to handling a request]]
3. [[#3. What is a process?|What is a process?]]
4. [[#4. What is a thread?|What is a thread?]]
5. [[#5. Process vs thread|Process vs thread]]
6. [[#6. How memory is assigned to a process|How memory is assigned to a process]]
7. [[#7. What happens when a backend application starts|What happens when a backend application starts]]
8. [[#8. How the CPU executes and schedules work|How the CPU executes and schedules work]]
9. [[#9. Concurrency vs parallelism|Concurrency vs parallelism]]
10. [[#10. Multiple processes and multiple threads|Multiple processes and multiple threads]]
11. [[#11. Race conditions and shared memory|Race conditions and shared memory]]
12. [[#12. Locks, mutexes, semaphores, and critical sections|Locks, mutexes, semaphores, and critical sections]]
13. [[#13. Async mutexes: why asynchronous code needs a different kind of lock|Async mutexes: why asynchronous code needs a different kind of lock]]
14. [[#14. I/O-bound vs CPU-bound backend work|I/O-bound vs CPU-bound backend work]]
15. [[#15. How Node.js handles a single JavaScript thread and asynchronous work|How Node.js handles a single JavaScript thread and asynchronous work]]
16. [[#16. How Go handles goroutines and multiple CPU cores|How Go handles goroutines and multiple CPU cores]]
17. [[#17. Redis snapshots, fork, and copy-on-write|Redis snapshots, fork, and copy-on-write]]
18. [[#18. Database contention example: SQL Server clustered index inserts|Database contention example: SQL Server clustered index inserts]]
19. [[#19. Process IDs, thread IDs, and useful operating-system terms|Process IDs, thread IDs, and useful operating-system terms]]
20. [[#20. How many processes or threads should a backend use?|How many processes or threads should a backend use?]]
21. [[#21. Backend engineering checklist|Backend engineering checklist]]
22. [[#22. Tricky questions and answers|Tricky questions and answers]]
23. [[#23. Practical experiments|Practical experiments]]
24. [[#24. What this lecture has not covered yet|What this lecture has not covered yet]]
25. [[#25. Glossary|Glossary]]
- [[#Final mental model|Final mental model]]

---

## 1. Why backend execution patterns matter

A backend developer often writes code that looks simple:

```javascript
app.get("/orders", async (req, res) => {
  const orders = await db.orders.findMany();
  res.json(orders);
});
```

But this code hides several layers of work, and it raises some important questions:

- **The main questions:**
  - How does an application become a running process?
  - What is the difference between a process and a thread?
  - Where do variables and objects live in memory?
  - Does a process receive a fixed amount of RAM when it starts?
  - How can multiple threads access the same data?
  - What happens when two threads update the same variable?
  - How does the CPU decide which work gets executed?
  - Why can adding more processes or threads make an application slower?
  - How can a single-threaded runtime serve many concurrent requests?
  - When should work be parallelized, and when should it remain sequential?

These questions become especially important when working on APIs, database-heavy applications, caching systems, queues, file processing, and high-traffic services.

---

## 2. The big picture: from starting a server to handling a request

Consider a simple Node.js backend:

```bash
node server.js
```

A simplified execution flow is:

```mermaid
flowchart LR
  Client["Client Request"] --> Net["OS Network Stack & Socket"]
  Net --> Runtime["Language Runtime (e.g., Node.js Event Loop / Go Scheduler)"]
  Runtime --> App["Application Code (Route Handler / Business Logic)"]
  App --> DB["Database / External I/O"]
  Runtime --> OS["Operating System Kernel (Threads, Memory, I/O)"]
  OS --> HW["CPU & RAM"]
```

*This is a simplified conceptual flow. The actual implementation depends on the operating system, Node.js version, network API, and runtime internals.*

### Important distinction

The operating system does not understand your business logic. It does not know that your code is:

```javascript
await db.orders.findMany();
```

It understands lower-level operations such as:

- Creating processes and threads.
- Managing virtual memory.
- Scheduling runnable threads.
- Reading and writing file descriptors.
- Handling network sockets.
- Managing permissions and system resources.

Your language runtime translates higher-level application behavior into operations that use these operating-system facilities.

### A backend has multiple execution layers

| Layer | Responsibility |
| --- | --- |
| Application | Business logic, routes, validation |
| Runtime | Executes language code and manages asynchronous work |
| Operating system | Processes, threads, memory, scheduling, I/O |
| CPU | Executes machine instructions |
| RAM | Stores active program data and instructions |
| Network stack | Moves network data between applications and machines |
| Database | Executes queries and manages database data and concurrency |

> [!note] Remember
> A backend application's execution model is a combination of the language runtime and the operating system, not just the programming language.

---

## 3. What is a process?

### 3.1 Simple definition

A **process** is a running instance of a program.

A program sitting on your disk is not necessarily running. When you execute it, the operating system creates a process and provides the resources and execution environment required to run it.

For example:

```bash
node server.js
```

This starts a Node.js process that runs your application.

Other examples:

- Starting Chrome creates browser-related processes.
- Starting Redis creates a Redis server process.
- Starting PostgreSQL creates database processes or worker processes, depending on its architecture.
- Starting a Python script creates a Python process.

### 3.2 What does a process contain?

A process is more than a set of instructions. Its operating-system execution context includes or refers to:

- A virtual address space.
- Program code and loaded libraries.
- Heap and stack memory.
- One or more threads.
- Open file descriptors or handles.
- Process credentials and permissions.
- Environment variables and arguments.
- Resource accounting and operating-system metadata.

A process normally begins with at least one thread, often called the **main thread**.

### 3.3 Process isolation

One of the most important properties of processes is that they normally have **separate virtual address spaces**.

Imagine two backend processes:

```mermaid
flowchart LR
  subgraph PA["Process A (Isolated Virtual Address Space)"]
    VA["let balance = 100"]
  end
  subgraph PB["Process B (Isolated Virtual Address Space)"]
    VB["Private Memory (Cannot directly read Process A's balance)"]
  end
  PA -.->|"IPC (Sockets, Pipes, Shared Memory, Queues)"| PB
```

If Process A creates a variable:

```javascript
let balance = 100;
```

Process B cannot normally access that variable by simply referring to its name or address.

Each process has its own virtual address space. The same numerical virtual address in two processes can refer to different physical memory.

This isolation improves reliability and security. A crash or memory corruption in one ordinary process does not automatically corrupt another process's private memory.

#### Can processes communicate?

Yes. Separate address spaces do not mean processes cannot communicate.

Common **inter-process communication (IPC)** mechanisms include:

- Pipes.
- Unix domain sockets.
- TCP sockets.
- Shared memory.
- Message queues.
- Signals.
- Files.

For example, two Node.js worker processes can exchange messages using IPC. A Node.js API process can communicate with Redis over TCP.

### 3.4 Parent and child processes

A process can create another process.

On Unix-like systems, `fork()` creates a child process based on the calling process. Other operating systems use different process-creation mechanisms.

A child process has its own process identity and virtual address space. Some resources may initially be inherited or shared according to the operating system's rules.

The exact behavior depends on the operating system and process-creation mechanism.

---

## 4. What is a thread?

### 4.1 Simple definition

A **thread** is an execution path inside a process.

A process provides the resource environment. A thread is one of the units of execution that the operating system can schedule on a CPU.

A process can have:

- One thread.
- Two threads.
- Hundreds of threads.
- A dynamically changing number of threads.

For example, a multithreaded backend process may have multiple execution threads sharing one process address space (e.g., request-handling threads, background worker threads, and monitoring threads).

### 4.2 What does each thread have?

Each thread has its own execution state, including:

- Thread ID.
- Program counter / instruction pointer.
- CPU register state.
- Stack.
- Scheduling state.

Threads in the same process normally share:

- Heap allocations.
- Global and static data.
- Program code.
- Loaded libraries.
- Process resources such as many open file descriptors.

This is the crucial difference: threads share the process's address space, but each thread has its own stack and execution state.

### 4.3 Example: two threads using the same object

Imagine a backend process contains:

```javascript
const sharedData = {
  totalOrders: 100
};
```

Conceptually, two native threads inside the same process could access the same shared object:

- Thread 1 reads `sharedData.totalOrders`
- Thread 2 reads `sharedData.totalOrders`
- Thread 1 updates `sharedData.totalOrders`
- Thread 2 updates `sharedData.totalOrders`

If both threads modify shared data without coordination, the result may be incorrect.

This is why synchronization mechanisms such as **mutexes** and **atomic operations** exist.

> [!note] Language caveat
> This example describes shared-memory multithreading in general. Ordinary JavaScript code in Node.js does not automatically execute on multiple JavaScript threads. Node.js `worker_threads` and shared-memory APIs have their own rules, discussed later.

---

## 5. Process vs thread

| Aspect | Process | Thread |
| --- | --- | --- |
| Meaning | Running program instance | Execution path inside a process |
| Address space | Normally separate | Shared with other threads in the process |
| Heap | Process-specific address space | Shared process heap |
| Stack | Has thread stack(s) | Each thread has its own stack |
| CPU registers | Each executing thread has its own state | Own register state |
| Isolation | Stronger isolation | Less isolation |
| Communication | Often IPC | Shared memory can be used directly |
| Creation cost | Generally higher | Generally lower |
| Failure impact | Often isolated from other processes | A serious thread failure can affect the whole process |
| Synchronization | IPC or shared-memory synchronization | Locks, atomics, condition variables, etc. |

### Memory picture

```mermaid
flowchart TB
  subgraph Process["Process Virtual Address Space"]
    Shared["Shared Across Threads: Code, Static/Global Data, Heap, Open File Descriptors"]
    subgraph T1["Thread 1"]
      S1["Private Stack + Registers + PC"]
    end
    subgraph T2["Thread 2"]
      S2["Private Stack + Registers + PC"]
    end
    T1 --> Shared
    T2 --> Shared
  end
```

### Which one is better?

Neither is universally better.

Choose **multiple processes** when you need:

- Isolation between workers.
- Independent failure boundaries.
- Separate memory spaces.
- Process-level scaling.
- A way to use multiple CPU cores with separate runtime instances.

Choose **multiple threads** when you need:

- Parallel work within one process.
- Shared-memory communication.
- Lower overhead than separate processes in many situations.
- Thread-based libraries or runtimes.

But shared memory creates synchronization complexity. Processes use more independent memory, but process isolation and IPC can make some designs easier to reason about.

---

## 6. How memory is assigned to a process

This is one of the most important parts of the lecture.

### 6.1 Does the OS give every process a fixed amount of RAM?

No. Starting a process does not mean the operating system immediately reserves a fixed, fully resident block of physical RAM for it.

The operating system gives the process a **virtual address space**. Memory pages are mapped to physical memory as needed, subject to operating-system policies and resource limits.

A process may reserve or map a large virtual address range without every byte occupying physical RAM at that moment.

### 6.2 Virtual memory

Every process works with virtual addresses.

The CPU uses the **Memory Management Unit (MMU)**, together with page tables maintained by the operating system, to translate virtual addresses into physical memory addresses.

A **page** is a fixed-size unit of virtual-memory management. A common page size on many systems is 4 KiB, although larger pages also exist.

#### Why virtual memory is useful

- Processes can have isolated address spaces.
- Programs do not need to know physical RAM addresses.
- The OS can move or map memory flexibly.
- Memory can be shared intentionally.
- Pages can be loaded on demand.
- Memory protection can prevent invalid access.

### 6.3 Main memory areas in a typical process

The exact layout depends on the platform and runtime, but a simplified picture is:

#### Code / text segment

Contains executable machine instructions and often read-only program data.

#### Static / global data

Contains data with static storage duration, such as global and static variables in many compiled languages.

#### Heap

Used for dynamic allocations, such as objects and data structures created while a program runs.

Example in a language with explicit allocation:

```c
int *number = malloc(sizeof(int));
```

The allocated object is typically in heap memory.

In JavaScript:

```javascript
const user = {
  id: 10,
  name: "Alex"
};
```

The object is managed by the JavaScript runtime and is generally stored in managed heap memory. The variable binding itself and the object it refers to are not necessarily stored in the same place.

#### Stack

Each thread has its own stack. It is commonly used for function-call frames, local variables, return addresses, and saved execution state.

```text
main()
  └── handleRequest()
        └── calculateTotal()
```

As functions call other functions, stack frames are created. When functions return, their frames are removed.

> [!note] Important
> Not every local variable must physically live on the stack. Compilers and runtimes can optimize storage into registers, eliminate variables, or place values elsewhere.

### 6.4 Example: a 16 GB machine

Suppose your computer has 16 GB of physical RAM.

That does not mean:

- Every process gets 16 GB.
- Every process gets an equal 1 GB if there are 16 processes.
- A Node.js process automatically receives all 16 GB.
- Four CPU cores mean four separate 4 GB memory pools.

Instead, the operating system manages physical memory among:

- The kernel.
- Running processes.
- File-system cache.
- Shared memory.
- Device and graphics usage.
- Other system needs.

#### Example (illustrative only)

- **Operating system and background services:** 3 GB
- **Browser:** 3 GB
- **Database:** 2 GB
- **Backend process A:** 500 MB
- **Backend process B:** 500 MB
- **Other applications and caches:** 2 GB
- **Remaining available / reclaimable memory:** 5 GB
- **Total:** 16 GB

These are example numbers, not an allocation rule.

The OS may reclaim caches, swap pages, or deny allocations when memory pressure becomes severe. Containers and process limits can also restrict memory independently of total machine RAM.

### 6.5 Memory usage terms you should know

- **Virtual size (VSZ/VIRT):** Amount of virtual address space mapped or reserved by a process.
- **Resident Set Size (RSS):** Physical memory currently resident for the process, including pages that may be shared.
- **Private memory:** Memory not shared with other processes.
- **Shared memory:** Pages mapped into more than one process.
- **Heap usage:** Memory used by dynamic allocations or a runtime's managed heap.
- **Stack usage:** Memory used for thread stacks.
- **Swap:** Disk-backed space used when memory pages are moved out of physical RAM.

Do not treat VSZ, RSS, heap size, and private memory as interchangeable measurements.

---

## 7. What happens when a backend application starts

Let's follow a simplified Linux example:

```bash
node server.js
```

### Step-by-step

- **Step 1 — Shell receives the command:** Your terminal shell parses the command and identifies the executable and arguments.
- **Step 2 — Operating system creates a process:** The OS creates a process execution environment for Node.js. On Unix-like systems, shells commonly use `fork()`/`exec()` patterns, though implementation details vary. The new process receives a process ID (PID).
- **Step 3 — Executable and libraries are loaded:** The operating system maps the executable and required shared libraries into the process's virtual address space.
- **Step 4 — Runtime initialization:** Node.js initializes its runtime, including its V8 JavaScript engine and event-loop-related infrastructure.
- **Step 5 — JavaScript is loaded:** Node.js reads and executes the entry-point module.
- **Step 6 — Server creates a listening socket:** For example:

```javascript
server.listen(3000);
```

Node.js requests the operating system to create and bind a socket, then listen for incoming connections.

- **Step 7 — The process becomes idle or runnable as work arrives:** The application may wait for network events. Waiting for I/O does not necessarily mean the CPU is continuously executing the application.

```mermaid
flowchart TD
  A["Shell: node server.js"] --> B["OS creates process (PID)"]
  B --> C["Executable + shared libraries mapped into virtual memory"]
  C --> D["Node.js runtime starts (V8 + event loop)"]
  D --> E["server.js is loaded and executed"]
  E --> F["socket() -> bind() -> listen() on port 3000"]
  F --> G["Waits for events (idle until a connection or data arrives)"]
```

*This diagram is conceptual. The exact system calls and notification mechanism differ across operating systems.*

---

## 8. How the CPU executes and schedules work

### 8.1 CPU executes instructions, not entire applications at once

A CPU core executes machine instructions. The operating system schedules runnable threads onto available logical CPUs.

A process is not usually scheduled as one indivisible object. On modern general-purpose operating systems, the schedulable execution unit is typically a **thread**.

This distinction matters:

- A process contains resources and one or more threads.
- A thread is the execution context that gets scheduled.
- A CPU core executes the instructions of a scheduled thread.

### 8.2 One core, multiple runnable threads

Imagine one CPU core and three runnable threads:

```text
Single Logical CPU Core Timeline:
[Thread 1] -> [Thread 2] -> [Thread 3] -> [Thread 1] -> [Thread 2] ...
```

On a single logical CPU, the threads take turns executing. The system can switch between them rapidly, creating the experience that many tasks are progressing together.

This is **concurrency**, not simultaneous execution on that one logical CPU.

### 8.3 Time slicing

The scheduler decides which runnable thread should execute.

A thread may stop running because:

- Its time slice or scheduling opportunity ends.
- It blocks waiting for I/O or a lock.
- It voluntarily yields.
- A higher-priority or otherwise preferred runnable thread is selected.
- An interrupt or other scheduling event occurs.

Modern schedulers are more sophisticated than a simple fixed round-robin queue. Scheduling policy differs by operating system and workload.

### 8.4 Context switching

A **context switch** occurs when the CPU stops executing one thread and starts executing another.

The system must preserve and restore execution state such as:

- Program counter.
- CPU registers.
- Stack pointer.
- Scheduling information.
- Relevant memory-management context.

Context switching has a cost. It can involve scheduler work, cache disruption, and memory-management effects. It is not automatically bad: switching is necessary to share CPU time and keep the system responsive.

### 8.5 What if a thread waits for disk or network I/O?

If a thread blocks waiting for an operation, it generally cannot make progress on that operation until the required event occurs.

The scheduler can run another runnable thread instead.

For example:

```text
Thread A: request disk read ───── waits
Thread B: performs calculation ───── runs
Thread C: handles another request ─── runs
Thread A: disk read completes ───── becomes runnable
```

This is one reason asynchronous I/O and thread pools can improve resource utilization.

### 8.6 Multiple cores

Suppose a computer has four logical CPUs available.

The operating system can schedule four runnable threads at the same time, one on each logical CPU:

```text
Logical CPU 1: [Thread A executing]
Logical CPU 2: [Thread B executing]
Logical CPU 3: [Thread C executing]
Logical CPU 4: [Thread D executing]
```

This is true **parallel execution**, assuming the workload and CPU topology allow it.

A machine may expose more logical CPUs than physical cores due to **simultaneous multithreading (SMT)**, such as Intel Hyper-Threading. Two logical CPUs on one physical core share execution resources; they are not equivalent to two completely independent physical cores.

---

## 9. Concurrency vs parallelism

These concepts are related but different.

- **Concurrency:** Multiple tasks make progress during overlapping periods. They may take turns on one CPU.
- **Parallelism:** Multiple tasks literally execute at the same time on different CPU execution resources.

### Backend example

Suppose an endpoint needs to:

1. Read a user from the database.
2. Read the user's orders.
3. Calculate a CPU-intensive recommendation score.
4. Send a response.

The database operations may spend much of their time waiting for I/O. The recommendation calculation may consume CPU continuously.

The best execution design depends on the work:

- Independent I/O operations may be initiated concurrently.
- CPU-heavy operations may benefit from parallel execution.
- Operations with data dependencies must respect their ordering.
- Shared mutable state may require synchronization.

> [!tip] Key idea
> Concurrency helps organize overlapping work. Parallelism helps execute independent work simultaneously.

---

## 10. Multiple processes and multiple threads

### 10.1 Multiprocess architecture

Imagine four backend worker processes:

```mermaid
flowchart TB
  In["Incoming connections"] --> W1["Process 1 (own memory)"]
  In --> W2["Process 2 (own memory)"]
  In --> W3["Process 3 (own memory)"]
  In --> W4["Process 4 (own memory)"]
```

Each process can run its own event loop or threads, depending on the runtime.

- **Advantages:**
  - Can use multiple CPU cores.
  - Provides process-level isolation.
  - One worker crashing may not bring down all other workers.
  - Can scale independently.
- **Costs and challenges:**
  - Separate heaps and runtime instances consume memory.
  - IPC may be needed for communication.
  - Duplicated caches can use additional memory.
  - Startup, monitoring, and deployment become more complex.
  - Shared state must be externalized or synchronized.

### 10.2 Multithreaded architecture

One process with four worker threads:

```mermaid
flowchart TB
  subgraph Proc["One process"]
    T1["Thread 1"] --> Heap["Shared heap and global data"]
    T2["Thread 2"] --> Heap
    T3["Thread 3"] --> Heap
    T4["Thread 4"] --> Heap
  end
```

- **Advantages:**
  - Threads can share data without copying it through a message channel.
  - Thread creation and switching are often cheaper than process creation and switching.
  - Multiple threads can execute on multiple cores.
- **Costs and challenges:**
  - Shared mutable data can cause race conditions.
  - Locks can create contention and deadlocks.
  - A serious failure in a thread can affect the process.
  - Debugging timing-dependent bugs is difficult.

### 10.3 More workers does not always mean more throughput

Imagine a machine with four logical CPUs.

Starting 100 CPU-heavy processes does not create 100 CPU cores.

The OS must schedule those runnable threads on the available CPUs. Many will wait, and extra scheduling and memory costs may reduce performance.

A useful initial mental model for CPU-bound worker pools is to start near the number of CPUs available to the process, then benchmark. It is not a universal rule: workload, SMT, memory bandwidth, runtime overhead, and other services all matter.

---

## 11. Race conditions and shared memory

### 11.1 What is a race condition?

A **race condition** happens when a program's result depends on the timing or ordering of operations that access shared state.

Example:

```javascript
let counter = 0;

// Imagine two threads run this operation concurrently.
counter = counter + 1;
```

It looks like one operation, but at a lower level it can involve:

1. Read the current value.
2. Add one.
3. Write the new value.

### 11.2 Lost update example

Suppose the counter starts at `2`:

```text
Initial counter = 2

Thread 1: reads 2  --> computes 2 + 1 = 3 --> writes 3
Thread 2: reads 2  --> computes 2 + 1 = 3 --> writes 3

Final counter = 3 (expected 4)
```

Both threads read the same old value. One update is lost.

This is called a **lost update**.

### 11.3 Why does it happen?

The operation is **not atomic**.

An **atomic operation** behaves as one indivisible operation from the perspective of competing threads. Other threads cannot observe or interleave with its internal partial steps in a way that violates its atomicity guarantee.

### 11.4 Other race-condition examples

- Two requests deducting money from the same account.
- Two workers claiming the same job.
- Two threads modifying the same in-memory cache entry.
- Two operations updating inventory simultaneously.
- Two processes writing to the same file without coordination.

> [!important] Important backend distinction
> A database can protect data with transactions, locks, constraints, and isolation levels. An in-memory mutex does not automatically protect data stored in a database, and a database transaction does not automatically protect a separate in-process variable.
>
> Use the synchronization mechanism that protects the resource being modified.

---

## 12. Locks, mutexes, semaphores, and critical sections

### 12.1 Critical section

A **critical section** is a section of code that accesses shared state and must obey a synchronization rule.

Example:

1. Read shared balance
2. Validate balance
3. Subtract payment
4. Write updated balance

If multiple threads can perform this sequence at once, the sequence may need protection.

### 12.2 Mutex

A **mutex** (mutual exclusion lock) allows only one owner at a time.

Pseudocode:

```text
lock(mutex)

try:
    update_shared_state()
finally:
    unlock(mutex)
```

The `finally` concept matters: the lock must be released even if the protected operation fails.

### 12.3 Semaphore

A **semaphore** manages a count of available permits.

- A **binary semaphore** can have one permit.
- A **counting semaphore** can allow a limited number of concurrent operations.
- **Example:** Allow at most five tasks to use a limited resource simultaneously.

A mutex represents exclusive ownership; a semaphore represents permits or capacity. They are related but not interchangeable in every design.

### 12.4 Read/write lock

A **read/write lock** can allow:

- Multiple readers at the same time.
- An exclusive writer when no conflicting readers or writers are active.

This can be useful when reads are frequent and writes are relatively rare, but fairness and writer starvation need consideration.

### 12.5 Deadlock

A **deadlock** occurs when tasks are stuck waiting for each other in a cycle.

Example:

```mermaid
flowchart LR
  T1["Thread 1 holds Lock A, waits for Lock B"] -->|"waits for"| T2["Thread 2 holds Lock B, waits for Lock A"]
  T2 -->|"waits for"| T1
```

Ways to reduce deadlock risk:

- Acquire locks in a consistent global order.
- Keep critical sections small.
- Avoid waiting for network or disk operations while holding a lock.
- Use timeouts where appropriate.
- Release locks reliably.
- Minimize the number of locks a task needs.

### 12.6 Lock contention

**Lock contention** occurs when multiple tasks compete for the same lock.

If one thread holds a lock for a long time, others must wait.

More threads can therefore produce **less throughput** if they spend too much time waiting for shared resources.

A lock protects correctness; it does not automatically improve performance.

---

## 13. Async mutexes: why asynchronous code needs a different kind of lock

This is particularly important for backend developers using JavaScript, Rust, or asynchronous runtimes.

### 13.1 A normal mutex

A traditional blocking mutex may make the calling OS thread wait until the lock becomes available.

That can be appropriate in synchronous multithreaded code.

But consider an asynchronous runtime with a small number of worker threads. Blocking one of those threads while waiting for a lock can prevent unrelated asynchronous tasks from making progress.

### 13.2 Async mutex

An **async mutex** allows a task to wait for a lock without blocking the underlying runtime thread.

Conceptually:

```javascript
await mutex.lock();

try {
  await doSomethingAsync();
  updateSharedState();
} finally {
  mutex.unlock();
}
```

*This is pseudocode. The exact API depends on the language and library.*

The task pauses at the `await`. The runtime can run other tasks while the lock is unavailable.

When the lock becomes available, the waiting task can resume.

### 13.3 Normal mutex vs async mutex

| Aspect | Blocking mutex | Async mutex |
| --- | --- | --- |
| Waiting behavior | Can block the OS thread | Suspends the async task |
| Typical use | Synchronous multithreaded code | Async task runtimes |
| Runtime impact | May occupy a worker thread while waiting | Can let the runtime run other tasks |
| Lock acquisition | Usually synchronous | Often awaited |
| Main risk | Thread blocking and contention | Long lock hold times and task-level contention |

### 13.4 A dangerous async-lock pattern

```javascript
await mutex.lock();

try {
  const result = await fetch("https://example.com");
  updateSharedState(result);
} finally {
  mutex.unlock();
}
```

This holds the lock across a network wait.

If the network call takes two seconds, other tasks needing the same lock may wait for those two seconds.

A better design may be:

1. Acquire the lock.
2. Read or reserve the necessary state.
3. Release the lock.
4. Perform the network operation.
5. Reacquire the lock.
6. Validate assumptions and commit the update.

This is not always possible, because correctness may require the state to remain protected. The design must account for state changes while the lock is released.

### 13.5 Does Node.js need mutexes?

Ordinary JavaScript callbacks on one Node.js event loop execute one at a time, so two JavaScript callbacks do not simultaneously mutate the same ordinary JavaScript object on that same event-loop thread.

However, synchronization can still matter when using:

- `worker_threads`.
- `SharedArrayBuffer`.
- `Atomics`.
- Native addons.
- Multiple processes.
- External shared resources such as databases and files.

An async mutex can also be useful for coordinating multiple asynchronous tasks that share a logical resource, even if they run on one JavaScript thread. In that case it protects the **ordering of asynchronous operations**, not simultaneous CPU execution.

---

## 14. I/O-bound vs CPU-bound backend work

The first lecture emphasizes an important question: **What is your backend actually doing?**

Not all application work needs the CPU continuously.

### 14.1 CPU-bound

A task is **CPU-bound** when its progress is mainly limited by computation.

Examples:

- Image resizing or video encoding.
- Large cryptographic computations.
- Compression.
- Large data transformations.
- CPU-heavy report generation.
- Machine-learning inference on CPU.

The CPU is actively executing instructions for much of the task.

### 14.2 I/O-bound

A task is **I/O-bound** when it spends much of its time waiting for external input/output.

Examples:

- Waiting for a database query.
- Waiting for an HTTP API.
- Reading a file.
- Writing a file.
- Waiting for a network response.

The CPU may be free to execute other work while the I/O operation is pending.

### 14.3 Timeline example

Suppose three requests each need 100 ms of database waiting and 5 ms of JavaScript processing.

A blocking, sequential design might look like:

```text
Request A: [5 ms CPU][100 ms wait]
Request B:                         [5 ms CPU][100 ms wait]
Request C:                                                   [5 ms CPU][100 ms wait]
```

An asynchronous design can overlap the waits:

```text
Request A: [5 ms CPU][--------- waiting for DB ---------][response]
Request B:      [5 ms CPU][--------- waiting for DB ---------][response]
Request C:           [5 ms CPU][--------- waiting for DB ---------][response]
```

*This is conceptual. Real timing depends on the database, connection pool, event loop, CPU, and network.*

### 14.4 Why adding threads is not always the answer

For I/O-bound work, asynchronous I/O can support many outstanding operations without dedicating one blocked thread to each operation.

For CPU-bound work, asynchronous syntax alone does not make computation parallel. A CPU-heavy function running on the JavaScript event-loop thread can still delay other callbacks.

The correct question is not `"Should I add threads?"` It is:

- Is the work CPU-bound or I/O-bound?
- Is the operation blocking?
- Can independent operations overlap?
- Does the runtime already use a worker pool?
- Is parallel execution beneficial?
- Is there a shared resource that will become a bottleneck?

---

## 15. How Node.js handles a single JavaScript thread and asynchronous work

This is essential because Node.js is often described as "single-threaded." That statement is incomplete.

### 15.1 What is single-threaded?

In a typical Node.js application, JavaScript callbacks for a given isolate/event loop execute on **one main JavaScript thread at a time**.

That does not mean the entire Node.js process contains only one thread.

Node.js also uses runtime and operating-system facilities, including **libuv's worker pool** for certain operations, and it can create additional threads through **worker threads**.

### 15.2 Simplified Node.js architecture

```mermaid
flowchart TB
  JS["Main JS Thread (V8 Isolate & Event Loop)"] -->|"Network I/O"| OS["OS Kernel Readiness/Completion (epoll / kqueue / IOCP)"]
  JS -->|"Selected FS / Crypto / DNS"| Pool["libuv Worker Pool"]
  JS -->|"Explicit CPU Parallelism"| WT["worker_threads (Separate Isolates)"]
  OS -->|"Ready Events"| JS
  Pool -->|"Completed Callbacks"| JS
  WT -->|"Messages / SharedArrayBuffer"| JS
  JS -->|"Messages / SharedArrayBuffer"| WT
```

*This is a conceptual diagram, not a complete internal thread map. Not every asynchronous operation uses the libuv worker pool.*

### 15.3 Example: asynchronous database request

```javascript
app.get("/users", async (req, res) => {
  const users = await db.user.findMany();
  res.json(users);
});
```

A simplified sequence:

1. JavaScript starts executing the route handler.
2. The database client sends a request over a socket.
3. The handler reaches `await`.
4. The current JavaScript call stack can finish; the event loop can process other ready callbacks.
5. The database server executes the query.
6. Network data arrives.
7. The runtime schedules the continuation.
8. JavaScript resumes and sends the response.

The database query is not necessarily being executed by a Node.js worker thread. It is usually executed by the database server. Node.js is waiting for the result over the network.

### 15.4 Does `async`/`await` create a new thread?

No.

```javascript
async function calculate() {
  const result = veryHeavyCalculation();
  return result;
}
```

If `veryHeavyCalculation()` is CPU-intensive synchronous JavaScript, it runs on the current JavaScript thread and can block that event loop.

The `async` keyword does not automatically move the calculation to another CPU core.

### 15.5 What uses the libuv worker pool?

Depending on the API and platform, operations such as some filesystem work, selected crypto operations, and name-resolution work can use libuv's worker pool.

Network socket I/O generally uses operating-system readiness/completion mechanisms rather than consuming one worker-pool thread per socket.

The worker pool has 4 threads by default. You can change this with the `UV_THREADPOOL_SIZE` environment variable (maximum 1024). Increasing it is not automatically beneficial, because it can increase contention and resource usage.

Name resolution is a good example of the detail that matters here: `dns.lookup()` uses the worker pool, while the `dns.resolve*()` functions do network queries without it.

### 15.6 Worker threads

Node.js provides `worker_threads` for executing JavaScript in parallel using separate worker threads and JavaScript isolates.

Example:

```javascript
// main.js — conceptual example
const { Worker } = require("node:worker_threads");

const worker = new Worker("./cpu-worker.js");

worker.on("message", (result) => {
  console.log("Result:", result);
});
```

Workers can communicate using messages. Shared memory can be used with `SharedArrayBuffer` and `Atomics`, with appropriate synchronization.

Use worker threads when you have CPU-heavy JavaScript work that should not block the main event loop.

### 15.7 Node.js mental model

| Work | Where it happens |
| --- | --- |
| Normal JavaScript callback | Main JS thread |
| `await` on network request | JS task suspends; runtime handles I/O |
| Database query | Usually executes on database server |
| Many socket operations | OS I/O mechanisms + event loop |
| Certain filesystem operations | May use libuv worker pool |
| Selected crypto operations | May use libuv worker pool |
| CPU-heavy JavaScript | Main JS thread unless moved to workers |
| `worker_threads` code | Separate worker thread / isolate |

> [!tip] Interview takeaway
> Node.js is commonly single-threaded at the JavaScript event-loop level, not necessarily single-threaded as an entire process.

---

## 16. How Go handles goroutines and multiple CPU cores

Go uses **goroutines** as lightweight units of concurrent execution.

### 16.1 Goroutine

A goroutine is not the same thing as an operating-system thread.

You can start one with:

```go
go doWork()
```

The Go runtime multiplexes many goroutines onto a much smaller number of operating-system threads. The exact number of threads depends on the workload (for example, how many are blocked in system calls) and configuration.

### 16.2 Simplified Go scheduler model

Go's scheduler is commonly explained using the **G-M-P model**:

- **G:** Goroutine.
- **M:** OS machine thread.
- **P:** Processor resource required to execute Go code.

```mermaid
flowchart LR
  G1["Goroutines (G): Lightweight tasks"] --> P["Logical Processors (P) + Run Queues"]
  P --> M["OS Machine Threads (M)"]
  M --> CPU["Physical / Logical CPU Cores"]
```

*This is a simplified model. The Go scheduler includes local and global queues, work stealing, blocking behavior, and other mechanisms.*

The number of Ps is set by `GOMAXPROCS`. It limits how many threads can execute Go code at the same time, not how many threads or goroutines can exist. By default it follows the number of logical CPUs available to the process (since Go 1.25, a container's cgroup CPU limit is also considered).

### 16.3 Why goroutines are useful

- They are relatively lightweight compared with creating an OS thread for every task.
- The runtime can schedule many goroutines.
- Goroutines can wait without necessarily blocking an OS thread for the entire wait.
- The runtime can use multiple CPU cores for parallel execution.

### 16.4 Does Go eliminate race conditions?

No.

Goroutines can access shared memory. If multiple goroutines update shared state without synchronization, data races can occur.

Go provides tools such as:

- `sync.Mutex`.
- `sync.RWMutex`.
- Channels.
- `sync/atomic`.
- The race detector.

Example:

```go
var counter int
var mu sync.Mutex

func increment() {
    mu.Lock()
    counter++
    mu.Unlock()
}
```

The mutex protects the shared counter.

### 16.5 Node.js vs Go

| Aspect | Node.js | Go |
| --- | --- | --- |
| Main concurrency model | Event loop and async I/O | Goroutines and runtime scheduler |
| Ordinary application code | Usually one JS thread per isolate | Many goroutines |
| CPU parallelism | Worker threads or multiple processes | Runtime schedules goroutines across OS threads |
| Shared-memory synchronization | Relevant with workers/shared memory | Relevant across goroutines |
| I/O handling | Event loop and OS facilities | Runtime network poller and goroutines |
| Common strength | I/O-heavy applications and JavaScript ecosystem | Concurrent services with goroutines |

Neither language is universally faster. Performance depends on workload, implementation, libraries, database behavior, and deployment.

---

## 17. Redis snapshots, fork, and copy-on-write

This is one of the most interesting examples in the second lecture.

### 17.1 The problem: taking a consistent snapshot

Imagine Redis has a large in-memory dataset.

It needs to create a snapshot and write the data to disk.

A snapshot should represent a consistent view of the data at a particular logical point in time.

But what if the dataset changes while the snapshot is being written?

Example:

```text
Time 1: key A = 10
Time 2: snapshot starts
Time 3: key A changes to 20
Time 4: snapshot is still being written
```

If the snapshot process reads arbitrary values while the live dataset changes, the output could mix states from different moments.

A snapshot needs a consistency strategy.

### 17.2 The `fork()` approach

On Unix-like systems, Redis can use `fork()` to create a child process for background persistence.

Conceptually:

- The parent continues handling requests while the child performs persistence work.
- The child sees the memory state as it existed at the fork boundary, subject to copy-on-write semantics.

### 17.3 Copy-on-write (COW)

A naive mental model of `fork()` is that the OS immediately copies every byte of the parent's memory into the child. Modern operating systems generally avoid doing that for ordinary fork semantics.

Instead, parent and child initially share physical memory pages marked so that writes trigger special handling.

```mermaid
flowchart TB
  Parent["Parent Redis Process (Serving Client Requests)"] -->|"Writes to Key A"| Fault["Page Fault -> OS Copies Affected Page"]
  Fault --> Private["Parent Gets Private Updated Page"]
  Child["Child Process (Writing RDB Snapshot)"] -->|"Reads Original Pages"| Shared["Unmodified Shared Physical Pages"]
```

When one process writes to a shared copy-on-write page:

1. A page fault occurs.
2. The OS creates a private copy of the page for the writer.
3. The writer updates its private copy.
4. The other process retains the original page.

### 17.4 Why this is efficient

- If the parent and child mostly read memory, many pages can remain physically shared.
- Only pages that are modified need to be copied.
- This can make background snapshots much more practical than eagerly copying a huge dataset.

### 17.5 Is copy-on-write free?

No.

Potential costs include:

- Page copying when writes occur.
- Memory pressure during the snapshot.
- CPU time spent handling page faults and copying pages.
- Increased memory usage if many pages are modified.
- Fork-related latency and operating-system overhead.

If the live dataset changes heavily while the child is writing, many pages may need private copies. This can cause substantial memory pressure.

For this reason the Redis documentation recommends setting `vm.overcommit_memory=1` on Linux (so `fork()` is not refused for a large dataset) and disabling Transparent Huge Pages (which make each copy-on-write copy much bigger and increase latency).

### 17.6 Important correction to the lecture's simplified wording

The child is not simply given a complete, independent physical copy of all memory at the instant of `fork()`. Parent and child initially share many physical pages through copy-on-write mappings.

The child's logical view remains consistent with the memory state at the fork boundary, while the parent can continue changing its own view.

Exact behavior and persistence guarantees depend on Redis version, configuration, operating system, and persistence mode.

> [!note] Backend lesson
> A process boundary plus copy-on-write can be a powerful way to do expensive background work without blocking the main service for the entire operation. But it has memory and latency trade-offs.

---

## 18. Database contention example: SQL Server clustered index inserts

The second lecture describes a real-world performance problem involving many concurrent inserts into a clustered index.

### 18.1 What is a clustered index?

In SQL Server, a clustered index determines how the table's data rows are organized in the clustered index's leaf level.

For an increasing key, new rows often target the right-most or last leaf page.

Example:

```text
Clustered key: 1, 2, 3, 4, 5, 6, 7 ...
```

The database must maintain the index's ordering and page structure.

### 18.2 The contention scenario

Imagine many application connections insert rows at the same time into a table with an increasing clustered key.

Several database workers may try to modify the same **hot page**.

The database must coordinate modifications to shared page structures.

The result can be:

- Workers waiting for **latches**.
- Reduced insert throughput.
- Increased latency.
- CPU time spent managing contention rather than doing useful work.

### 18.3 Lock vs latch

These terms are related but not identical.

- **Locks** generally protect logical database resources and transactional consistency.
- **Latches** are short-term internal synchronization mechanisms that protect in-memory structures such as database pages while they are being accessed or modified.

A hot index page can experience latch contention even when the issue is not simply a long-running transaction lock. In SQL Server this typically shows up as `PAGELATCH_EX` waits (different from `PAGEIOLATCH_*`, which means waiting for a page to be read from disk).

### 18.4 Why more threads can make it worse

Suppose 20 workers all need to modify the same page.

Only a limited number of conflicting modifications can proceed at once. The rest wait.

Adding more workers does not make the hot page accept unlimited concurrent writes.

```text
More workers
     |
     v
More requests for the same page
     |
     v
More contention / waiting
     |
     v
Potentially lower throughput
```

### 18.5 What did the lecture suggest?

The instructor described batching or arranging writes so that fewer concurrent workers compete for the same hot page.

The broader lesson is to identify the actual bottleneck rather than assuming that more connections, threads, or parallel work will always increase throughput.

### 18.6 Practical engineering considerations

Depending on the workload and database design, investigate:

- Whether the clustered key causes a hot right-most page.
- Whether inserts can be batched.
- Whether the application creates excessive concurrent insert streams.
- SQL Server wait statistics and latch-related waits.
- Index design and fill behavior.
- Whether a different key strategy is appropriate.
- Whether the `OPTIMIZE_FOR_SEQUENTIAL_KEY` index option helps (SQL Server 2019 and later).
- Whether the database is limited by CPU, storage, logging, or page contention.

> [!warning] Caution
> Do not blindly force all writes through one connection. That may reduce contention in one case but create a new serialization bottleneck. Measure before changing the architecture.

---

## 19. Process IDs, thread IDs, and useful operating-system terms

### 19.1 PID

A **Process ID (PID)** identifies a process within the operating system's process-ID namespace.

Example on Linux:

```bash
ps aux
```

You can inspect a process by PID:

```bash
ps -p 1234 -o pid,ppid,stat,comm
```

### 19.2 PPID

**Parent Process ID.** It identifies the parent process where applicable.

### 19.3 TID

**Thread ID.** On Linux, each kernel-scheduled thread has a thread ID (TID). The main thread's TID is the same number as the process ID (PID), while every other thread has its own TID and shares that PID.

Terminology and APIs differ across operating systems.

### 19.4 Useful Linux commands

```bash
# List processes
ps aux

# Show process tree
pstree -p

# Inspect one process and its threads
ps -T -p <PID>

# Show threads in top
top -H -p <PID>

# Inspect process memory details
cat /proc/<PID>/status

# Inspect virtual memory mappings
cat /proc/<PID>/maps

# Show available logical CPUs
nproc

# Show CPU topology and hardware details
lscpu

# Show system memory
free -h
```

Replace `<PID>` with a real process ID. These are Linux commands; other operating systems have different tools.

### 19.5 Process states

Common Linux process/thread states include:

- **Running / runnable:** Executing or ready to be scheduled.
- **Sleeping:** Waiting for an event.
- **Uninterruptible sleep:** Often waiting on certain kernel I/O operations.
- **Stopped:** Execution suspended.
- **Zombie:** Process has exited but its parent has not yet collected its exit status.

The exact state representation is OS-specific.

---

## 20. How many processes or threads should a backend use?

There is no universal correct number.

The lecture gives an important rule-of-thumb idea: creating far more CPU-bound workers than available CPU execution capacity does not make the machine execute all of them simultaneously.

But worker sizing depends on the workload.

### 20.1 CPU-bound worker pool

A useful starting point is around the number of CPUs available to the process.

Then benchmark:

- Throughput.
- p50, p95, and p99 latency.
- CPU utilization.
- Context switches.
- Memory usage.
- Queue length.
- Lock contention.

The best number may be lower or higher depending on the workload and hardware.

### 20.2 I/O-bound server

An I/O-bound server may handle many more concurrent requests than CPU cores because many requests spend time waiting for external operations.

But concurrency still needs limits:

- Database connection-pool size.
- Upstream API limits.
- File descriptor limits.
- Memory per request.
- Queue size.
- Rate limits.
- Timeout budgets.

### 20.3 Why 100 processes on a 4-CPU machine may be harmful

If all 100 processes are CPU-bound and runnable:

- Only a limited number can execute simultaneously.
- The rest wait for CPU time.
- Context switching and scheduling overhead increase.
- Each process may use its own runtime and heap.
- Memory pressure may rise.
- Cache locality can become worse.
- The system may become slower rather than faster.

### 20.4 A better capacity-planning approach

Do not size workers from CPU count alone. Account for memory, I/O, runtime behavior, external services, and actual measurements.

---

## 21. Backend engineering checklist

When a backend endpoint becomes slow, ask these questions:

### CPU

- Is the process using one core heavily?
- Is a synchronous CPU-heavy function blocking the event loop?
- Are there too many runnable workers?
- Is context switching excessive?
- Would parallel execution actually help?

### Memory

- Is heap usage growing continuously?
- Is RSS much larger than expected?
- Are several processes duplicating large caches?
- Is the machine under memory pressure?
- Is garbage collection taking too much time?
- Are large allocations causing latency spikes?

### Threads and concurrency

- Are multiple workers modifying shared state?
- Is there a race condition?
- Is a mutex held too long?
- Are tasks waiting on the same lock?
- Could a deadlock occur?
- Is an async task blocking a runtime thread?

### I/O

- Is the database slow?
- Is the network slow?
- Is the connection pool exhausted?
- Are file operations blocking?
- Are there too many concurrent requests to an upstream service?

### Database

- Are transactions waiting on locks?
- Are internal latches contended?
- Is there a hot index page?
- Are inserts or updates unnecessarily serialized?
- Would batching help?
- Are indexes and query plans appropriate?

---

## 22. Tricky questions and answers

Try to answer each question before reading its answer.

**Q1. Is a program the same thing as a process?**
- **Answer:** No. A program is a set of instructions and related resources stored on disk. A process is a running instance with an execution environment and operating-system resources.

**Q2. Does every process have its own physical RAM chip?**
- **Answer:** No. Processes use virtual address spaces that are mapped to physical memory pages. The same physical page can sometimes be mapped into multiple processes.

**Q3. If a machine has 16 GB RAM, does every process receive 16 GB?**
- **Answer:** No. Physical memory is managed by the OS and shared among the kernel, processes, caches, and other consumers. Per-process limits may also apply.

**Q4. Do threads in the same process share everything?**
- **Answer:** No. They share the process address space and many process resources, but each thread has its own stack, registers, program counter, and execution state.

**Q5. Can two threads run at exactly the same time?**
- **Answer:** Yes, if the OS schedules them on different available logical CPUs and the machine has sufficient execution capacity.

**Q6. Can two threads execute in parallel on one logical CPU core?**
- **Answer:** Not as two independent software threads on one logical CPU at the same instant. They can make concurrent progress by taking turns. SMT can expose multiple logical CPUs on one physical core, but that is a different hardware arrangement.

**Q7. Does adding 100 processes to a 4-core machine make an application 25 times faster?**
- **Answer:** No. CPU-bound processes compete for the same limited CPU capacity. Extra processes may increase overhead and memory usage.

**Q8. Is a context switch always bad?**
- **Answer:** No. It has a cost, but it allows the OS to share CPU time, keep the system responsive, and run other work while a thread waits.

**Q9. Does `async` create a new thread in Node.js?**
- **Answer:** No. `async` and `await` provide asynchronous control flow. They do not automatically move CPU work to another thread.

**Q10. Can Node.js handle thousands of connections with one main JavaScript thread?**
- **Answer:** Yes, it can handle many concurrent I/O connections because it can use non-blocking I/O and an event loop. Actual capacity depends on memory, CPU, socket limits, application work, and downstream services.

**Q11. If Node.js uses one main JavaScript thread, can the Node.js process contain other threads?**
- **Answer:** Yes. Node.js uses runtime and worker-pool threads and can create worker threads. "Single-threaded" refers mainly to ordinary JavaScript execution on an isolate's event loop.

**Q12. Does `await fetch()` mean the CPU waits doing nothing?**
- **Answer:** No. The JavaScript task suspends while the network operation is pending. The event loop can process other ready work.

**Q13. If two threads increment a counter, is `counter++` always safe?**
- **Answer:** No. Unless the operation is protected or atomic under the language's memory model, concurrent increments can lose updates.

**Q14. Does a mutex make code faster?**
- **Answer:** Not by itself. It provides synchronization and correctness. Contention can reduce throughput.

**Q15. Why can an async mutex be better than a blocking mutex in an async runtime?**
- **Answer:** Waiting for an async mutex suspends the task rather than blocking the runtime thread. This allows the runtime thread to execute other tasks.

**Q16. Can an async mutex still cause a performance problem?**
- **Answer:** Yes. Long lock hold times and heavy contention can make many tasks wait even though the runtime thread itself is not blocked.

**Q17. Does `fork()` always immediately duplicate all process memory?**
- **Answer:** No. On systems with copy-on-write fork semantics, many pages are initially shared and copied only when written.

**Q18. Why does Redis use a child process for some background persistence work?**
- **Answer:** It can let the parent continue serving clients while the child writes a snapshot based on the fork-time memory view. Copy-on-write helps avoid eagerly duplicating every page.

**Q19. Is copy-on-write free?**
- **Answer:** No. Writes to shared pages can trigger page copies, page faults, CPU overhead, and additional memory usage.

**Q20. Can more database worker threads reduce insert throughput?**
- **Answer:** Yes. If they compete for the same hot page or shared internal structure, contention and waiting can outweigh the benefit of more parallel workers.

**Q21. Are database locks and latches the same thing?**
- **Answer:** No. Locks commonly protect logical transactional resources. Latches protect short-lived access to internal in-memory structures such as pages.

**Q22. Does one process always mean one thread?**
- **Answer:** No. A process can contain many threads.

**Q23. Can a thread exist without a process?**
- **Answer:** No. A thread belongs to a process, and every thread executes within a process. One process can own many threads.

**Q24. Does Go create one OS thread for every goroutine?**
- **Answer:** No. The Go runtime schedules many goroutines across OS threads.

**Q25. Does concurrency guarantee parallelism?**
- **Answer:** No. Concurrent tasks can take turns on one logical CPU. Parallelism requires multiple execution resources.

---

## 23. Practical experiments

These exercises help connect the diagrams to your own Linux environment.

### Experiment 1 — Observe a Node.js process

Create a file:

```javascript
// server.js
const http = require("node:http");

const server = http.createServer((req, res) => {
  res.end("Hello from Node.js");
});

server.listen(3000, () => {
  console.log("PID:", process.pid);
  console.log("Server listening on port 3000");
});
```

Run:

```bash
node server.js
```

In another terminal:

```bash
ps -p <PID> -o pid,ppid,stat,comm
```

Observe:

- PID.
- Parent PID.
- Process state.
- Command name.

### Experiment 2 — Inspect process threads

Run:

```bash
ps -T -p <PID>
```

Compare the main process information with its threads.

Try:

```bash
top -H -p <PID>
```

Observe thread-level CPU usage.

Do not assume that every thread shown is a JavaScript worker. Runtime internals and libraries can create threads too.

### Experiment 3 — Inspect memory

```bash
cat /proc/<PID>/status
```

Look for fields such as:

- `VmSize`
- `VmRSS`
- `VmData`
- `Threads`

Then inspect:

```bash
cat /proc/<PID>/maps
```

This gives a view of the process's virtual memory mappings.

### Experiment 4 — Observe CPU core count

```bash
nproc
lscpu
```

Compare logical CPU count with physical-core and thread information.

### Experiment 5 — See why synchronous CPU work blocks Node.js

Try:

```javascript
const http = require("node:http");

function heavyWork() {
  const end = Date.now() + 3000;
  while (Date.now() < end) {}
}

const server = http.createServer((req, res) => {
  if (req.url === "/heavy") {
    heavyWork();
    res.end("Heavy work finished");
    return;
  }

  res.end("Normal response");
});

server.listen(3000);
```

Send requests to `/heavy` and `/`.

Notice how synchronous CPU work blocks the main JavaScript event loop, delaying other callbacks.

*This is a demonstration only; do not use busy-waiting in production.*

### Experiment 6 — Explore Node.js worker threads

Create a small worker-thread example and compare:

- Main-thread responsiveness.
- Worker-thread CPU usage.
- Message-passing overhead.
- Total execution time.

The goal is to observe that moving CPU-heavy work to a worker can keep the main event loop responsive.

---

## 24. What this lecture has not covered yet

The supplied videos introduce backend execution patterns and go deeply into processes, threads, CPU scheduling, shared memory, and contention.

The following topics are useful next steps, but they are not fully explained in these two VTT files:

- How a TCP connection reaches a listening backend socket.
- `accept()`, socket queues, and connection handling.
- Blocking vs non-blocking I/O.
- `select`, `poll`, `epoll`, and other I/O notification mechanisms.
- Event-loop internals and event-loop phases.
- How HTTP servers distribute connections among workers.
- Backpressure and bounded queues.
- Thread-pool sizing and queue management.
- Detailed memory models and atomic memory ordering.
- Database transaction isolation and lock escalation.
- Idempotency and retry-safe backend operations.

The introduction video explicitly signals that later execution-pattern discussions will explore how applications accept connections, read and write connections, and interact with the kernel. These topics should be handled in later notes when their source videos are provided.

---

## 25. Glossary

- **Program:** Instructions and resources stored as an executable or script
- **Process:** A running instance of a program
- **Thread:** An execution path inside a process
- **PID:** Process ID
- **TID:** Thread ID
- **PPID:** Parent Process ID
- **CPU core:** Physical CPU execution core
- **Logical CPU:** A hardware execution context visible to the OS
- **Scheduler:** OS component that chooses runnable threads
- **Time slice:** A period of CPU execution allocated under a scheduling policy
- **Context switch:** Switching CPU execution from one thread to another
- **Virtual memory:** Address-space abstraction provided to a process
- **Physical memory:** Actual RAM
- **MMU:** Hardware that performs memory address translation and protection
- **Page:** Unit of virtual-memory management
- **Page fault:** Event raised when memory access needs OS handling
- **Heap:** Memory area used for dynamic allocations
- **Stack:** Per-thread memory used for call frames and execution state
- **RSS:** Resident Set Size; physical memory resident for a process
- **IPC:** Inter-process communication
- **Concurrency:** Multiple tasks make progress during overlapping periods
- **Parallelism:** Multiple tasks execute simultaneously
- **Race condition:** Result depends on timing or ordering of concurrent operations
- **Critical section:** Code that accesses shared state and needs coordination
- **Mutex:** Mutual-exclusion lock
- **Semaphore:** Synchronization primitive that manages permits
- **Deadlock:** Tasks wait on one another in a cycle and cannot progress
- **Lock contention:** Multiple tasks compete for the same lock
- **Async mutex:** Lock that lets an async task wait without blocking its runtime thread
- **I/O-bound:** Work limited mainly by input/output waiting
- **CPU-bound:** Work limited mainly by computation
- **Event loop:** Runtime mechanism that coordinates asynchronous callbacks and events
- **Worker pool:** A set of worker threads used for selected background operations
- **Goroutine:** Lightweight concurrent execution unit managed by Go runtime
- **Fork:** Unix-like process-creation operation
- **Copy-on-write:** Share memory pages until a process writes, then copy the affected page
- **Snapshot:** Point-in-time representation of data
- **Lock:** Synchronization mechanism often protecting logical resources
- **Latch:** Short-term synchronization protecting internal in-memory structures

---

## Final mental model

Keep these relationships clear:

```text
PROGRAM
  |
  +--> executed by OS --> PROCESS
                             |
                             +-- Virtual address space (mapped to RAM via pages)
                             +-- Resources (sockets, file handles, env)
                             +-- 1 or more THREADS
                                    |
                                    +-- Private stack + registers + program counter
                                    +-- Shared process heap
                                    +-- Scheduled onto logical CPUs

CONCURRENCY MODEL CHOICE
  |
  +-- Single JS event loop (Node.js)
  |     +-- Great for non-blocking I/O
  |     +-- CPU work can block loop unless moved to workers/processes
  |
  +-- Multiple OS processes
  |     +-- Strong isolation, separate memory, IPC needed
  |
  +-- Multiple OS threads
  |     +-- Shared memory, lower creation overhead, race/lock risk
  |
  +-- User-space green threads / runtime tasks (Go goroutines)
        +-- Many lightweight tasks scheduled onto OS threads
        +-- Still needs synchronization on shared mutable memory
        +-- Channels / message passing
```

> [!important] The most important backend-engineering lesson
> More processes, threads, or concurrency do not automatically make a system faster. Performance depends on the actual bottleneck: CPU, memory, I/O, locks, database pages, or downstream services. Understand where work executes, what it waits for, and which resources it shares before choosing an execution model.

---

*End of Part 1 — based on the first two supplied lectures.*
