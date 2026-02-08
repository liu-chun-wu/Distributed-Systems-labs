## Lab1 Demo One-Pager（口條稿）

### 1) What I implemented (high-level)

* This lab turns the fortune database into a **client–server distributed system**: one server holds the shared database state, multiple clients access it remotely.
* I implemented a simple **request/reply protocol over TCP**: newline-delimited JSON messages.
* The server handles each client in a **separate thread**, remains robust, and uses a **read/write lock** to keep the database consistent under concurrency.
* The client simulates local calls and **re-raises remote exceptions as local exception types** (without `eval`).

---

### 2) How it maps to course concepts

#### A) Architectural Model: Client–Server (Models + Fundamentals)

* This is the classic **client–server architecture model**: server offers services, clients request them via request/reply.
* Trade-offs: easy to understand and centralizes consistency, but creates **single point of failure** and potential **scaling bottleneck** (server capacity / bandwidth).

#### B) Communication Model: Request/Reply + RPC illusion (Communication)

* The protocol is a direct implementation of **request and reply primitives**.
* The client wrapper (`DatabaseProxy.read/write`) creates an **RPC-like abstraction**: the caller invokes `read()`/`write()` as if it were local; the middleware part (my code) does marshalling/unmarshalling + network exchange.
* Mapping to lecture terms:

  * **Stub** (client-side proxy): `DatabaseProxy._call()` packs args into JSON (marshalling), sends request, parses reply (unmarshalling).
  * **Skeleton/dispatcher** (server-side): `process_request()` validates request, dispatches to `Server.read/write`, returns result/error JSON.

#### C) Transparency (Fundamentals)

* **Access transparency**: same API as local database (`read/write`), network details hidden.
* **Concurrency transparency** (partially): multiple clients can access without corrupting state because server synchronizes critical sections.
* **Failure transparency** (limited): network/server failures surface as exceptions; we don’t mask failures with replication.

#### D) Fault models & RPC failure semantics (Models + Communication)

* We assume an **omission-style** mindset: messages may not arrive / processes may crash, and the system should fail predictably.
* In my current code, there is **no retry + no message IDs/history**, so the observable behavior is closest to **at-most-once** from the client perspective: if something goes wrong, the client raises `CommunicationError` instead of resending.

  * If we added timeouts + retries, we’d need **duplicate filtering** and possibly **history** to avoid duplicate execution (especially for non-idempotent ops like `write`).

#### E) Synchronization: Readers–Writers Lock (Lab requirement + concurrency)

* Server is multi-threaded, so database operations must be protected.
* I used a RWLock: multiple readers can proceed in parallel; writers exclude readers and other writers.
* Limitation: this RWLock is **reader-preference**, so it can cause **writer starvation** if readers keep coming. A fix is writer-preference (block new readers if writers wait) or a fair/FIFO RWLock.

#### F) Middleware perspective (CORBA lecture connection)

* CORBA formalizes this idea as **middleware**: stubs/skeletons generated from IDL, naming service, etc.
* My lab is essentially a **manual, minimal middleware**: JSON as a portable data representation + hand-written stub/skeleton. It lacks naming service, security services, stronger failure semantics.

#### G) Contrast with P2P (course perspective)

* This lab is centralized client-server; P2P aims to reduce central bottlenecks and single points of failure by distributing resources, but increases complexity (placement, lookup, replication).

---

### 3) Key design choices (and why)

* **Newline-delimited JSON**: simple framing over TCP streams; `readline()` makes message boundaries easy.
* **Robust server**: catch all exceptions and encode them in `{"error": {"name","args"}}` so one bad client doesn’t crash the server.
* **Remote exceptions feel local**: client dynamically creates exception type with the server’s class name (no `eval`) and raises it, improving transparency.
* **Locking on server (not client)**: because the shared resource is on the server; client-side locks can’t coordinate multiple independent clients.

---

### 4) Limitations / evaluation (what I would improve next)

* **Single server** → unreliable and potentially slow with many clients; next step is naming + multiple servers/replication.
* **No authentication/encryption** → anyone who can reach the port can access/modify the DB; integrity/confidentiality not addressed.
* **No retries / IDs / history** → can’t guarantee exactly-once under message loss or timeouts; future improvement is request IDs + duplicate filtering + reply history.
* **RWLock fairness**: current lock may starve writers; can switch to fair or writer-preference strategy.