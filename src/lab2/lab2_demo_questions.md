# TDDD25 Lab 2 — Demo Q&A Bank (Questions + Answers)

This document is a **demo-ready** Q&A bank for Lab 2 (ORB + Name Service).  
It contains the **questions** and **short, speakable answers** you can use during TA demos.

---

## A. Lab 2 “Additional questions” (from the lab handout)

### 1) How could you (re)implement Lab 1 using the middleware from Lab 2? Which parts would you keep?
**Answer:**
- Keep the **application logic** (e.g., fortune DB operations) and the **message semantics** (method + args, result/error).
- Replace direct socket code in the application with the ORB:
  - Client side: call `db.read()` / `db.write()` on a **Stub** instead of manually connecting to host/port.
  - Server side: use **Skeleton + Request** to accept connections and dispatch to the real DB object methods.
- Net effect: networking becomes **middleware responsibility**, application code stays “clean”.

### 2) Let’s say we have a stub for a remote database object. How much database state is kept in that local object?
**Answer:**
- Ideally **none of the DB state** is stored in the stub.
- The stub keeps only a **remote reference** (e.g., host/port) + code to marshal/unmarshal calls.
- If you add caching, that introduces **consistency/coherence** problems (stale reads, invalidation), which is beyond Lab 2.

### 3) Are there restrictions on the kinds of objects or return values we can wrap, while preserving the “remote looks local” illusion?
**Answer:**
- Yes. Everything sent/received must be **serializable** (here: JSON-friendly types).
- You can’t transparently send OS resources (file handles, sockets, locks) or arbitrary Python objects without custom encoding.
- “Remote looks local” is only an **interface illusion**: latency + partial failures make remote semantics different from local calls.

### 4) Why do we need both `Skeleton` and `Request` classes? Why not directly invoke owner methods inside `Skeleton`?
**Answer:**
- Splitting helps **concurrency + separation of concerns**:
  - Skeleton: `listen/accept` loop (must stay responsive).
  - Request: per-connection handler (parse JSON, dispatch, reply).
- If Skeleton handles everything inline, one slow call can block all others and break liveness checks.
- Restriction introduced: owner methods may be called concurrently → you must consider **thread safety** later.

---

## B. Architecture & Concepts (TA demo common questions)

### 1) Explain what “middleware” means in this lab. What is hidden from the application?
**Answer:**
- Middleware is the layer between the app and the network.
- It hides **message formatting, socket I/O, remote addressing**, and turns remote calls into “local-looking” calls via ORB.

### 2) What is the difference between the Name Service and the ORB?
**Answer:**
- Name Service = **directory/registry** (discovery): register, unregister, list peers.
- ORB = **invocation abstraction**: Stub/Skeleton that performs remote method calls (RMI).

### 3) What problem does the Name Service solve (discovery / naming)?
**Answer:**
- It maps a **type/namespace** to a set of currently registered peers (addresses).
- New peers can find existing peers without hardcoding locations.

### 4) Why must `object_type` be unique? What happens if two students use the same type?
**Answer:**
- It’s a shared global Name Service; `object_type` acts like a **namespace key**.
- Same type → you see each other’s peers and tests get polluted / inconsistent.

### 5) Where is the “border” between application code and middleware code in your solution?
**Answer:**
- Application: the Peer’s *meaningful operations* (e.g., check, later DB ops).
- Middleware: Stub/Skeleton/Request code that turns calls into messages and back.

### 6) Which transparency properties are you aiming for (access / location)?
**Answer:**
- Access transparency: calling `obj.method()` looks the same whether local or remote.
- Location transparency: caller doesn’t need to know where the object is (host/port).

### 7) Is Lab 2 peer-to-peer? If yes, why is the Name Service still centralized?
**Answer:**
- It’s a **step toward** P2P: peers are symmetric nodes.
- Name Service is centralized **for simplicity** (focus on ORB/RMI). Removing it requires decentralized discovery (DHT/gossip), later topics.

### 8) What is the role of `Peer` vs `Stub` vs `Skeleton`?
**Answer:**
- Peer: the local object exposing methods (and lifecycle register/unregister).
- Stub: client-side proxy (outgoing calls).
- Skeleton: server-side dispatcher (incoming calls).

### 9) What is “remote reference” in your implementation?
**Answer:**
- The stub stores the remote object’s **network address** (host, port). That’s the minimal reference needed to reach it.

---

## C. Request/Reply Protocol & Message Format

### 1) What does a request JSON look like (fields, meaning)?
**Answer:**
- `{"method": "<name>", "args": [ ... ]}`
- It’s the marshalled form of a method invocation.

### 2) What does a reply JSON look like for success vs error?
**Answer:**
- Success: `{"result": <value>}`
- Error: `{"error": {"name": "<ExceptionClass>", "args": [ ... ]}}`

### 3) How do you delimit messages on TCP (framing)? Why do you need a delimiter?
**Answer:**
- Use **newline-delimited JSON** (one JSON object per line).
- TCP is a stream; without framing you can’t know where one message ends.

### 4) Where do you marshal/unmarshal arguments and results?
**Answer:**
- Marshal in Stub before sending (method + args → JSON).
- Unmarshal in Request (JSON → call) and in Stub for reply (JSON → result/exception).

### 5) What happens if the remote sends malformed JSON?
**Answer:**
- Treat it as a **communication/protocol error** (raise `CommunicationError` on the client, or reply with CommunicationError on the server).

### 6) How do you handle unknown method names?
**Answer:**
- Server side: if owner has no such method, reply with an error (e.g., `AttributeError`).
- Client side: receives error and raises locally.

---

## D. Stub Behavior (Client-side proxy)

### 1) How does `__getattr__` help implement a generic stub?
**Answer:**
- When a method doesn’t exist locally, `__getattr__` is called.
- The stub uses it to create a callable that forwards to `_rmi(method_name, *args)`.

### 2) Walk through the “life of an RMI” in your code.
**Answer:**
1) App calls `stub.foo(1,2)`.
2) Stub marshals into JSON request and sends over TCP.
3) Skeleton accepts connection; Request parses JSON.
4) Request dispatches to owner’s `foo(1,2)`.
5) Reply JSON is sent back.
6) Stub parses reply and returns result or raises exception.

### 3) Does your stub keep a persistent TCP connection or open per call? Why?
**Answer:**
- Usually open **per call** (simpler, avoids reconnect issues and shared-state bugs).
- Persistent connections require connection management + failure recovery logic.

### 4) What information must the stub have to send a request?
**Answer:**
- Remote address (host/port) and the protocol (JSON schema + framing).

### 5) If you wanted static stubs (like CORBA IDL compiled stubs), what would change?
**Answer:**
- You would generate stub code from an interface spec (IDL).
- Better type safety and tooling, less runtime dynamism.

### 6) Advantages/downsides of dynamic invocation vs static invocation?
**Answer:**
- Dynamic: flexible, fewer generated files, quick prototyping.
- Static: safer types, clearer interfaces, better compile-time checking.

---

## E. Skeleton & Request Threading (Server-side proxy)

### 1) Why does `Skeleton` spawn `Request` threads?
**Answer:**
- To keep accepting new connections while handling existing ones.
- Prevents one slow request from blocking all others.

### 2) What happens if you handle everything in the accept loop?
**Answer:**
- The server becomes **single-threaded**: one slow client blocks subsequent calls.
- Can break liveness checks (`check()` delayed → peer removed).

### 3) Can your owner methods be called concurrently? Are they thread-safe?
**Answer:**
- Yes, if multiple requests arrive.
- For Lab 2 (mostly `check()`), it’s okay; later labs may need locks/serialization.

### 4) What resources must be protected if multiple requests arrive?
**Answer:**
- Shared mutable state inside owner (e.g., DB state, membership list, counters).

### 5) Failure mode if a single request blocks for a long time?
**Answer:**
- Thread exhaustion (if many block), slow responses, timeouts, membership removal.

---

## F. Remote Exceptions & Error Handling

### 1) How do you represent a remote exception in the reply message?
**Answer:**
- Reply includes `{"error": {"name": "<class>", "args": [...]}}`.

### 2) How do you reconstruct/raise an exception locally?
**Answer:**
- Use the received `name` and `args`.
- If the exception class doesn’t exist locally, dynamically create it (subclass `BaseException`) and `raise` it.

### 3) Why is it helpful that remote errors become local exceptions?
**Answer:**
- The caller can use normal `try/except` patterns.
- Preserves the “remote looks local” illusion at the API level.

### 4) What do you do for network failures (refused/reset/timeout)?
**Answer:**
- Raise `CommunicationError` (separate from application errors) so callers can distinguish network vs logic failure.

### 5) Do you distinguish application exceptions vs communication exceptions?
**Answer:**
- Yes:
  - Communication exceptions = protocol/socket problems.
  - Application exceptions = owner method errors (e.g., invalid operation).

---

## G. RMI Semantics & Failures (theory questions)

### 1) Which invocation semantics do you effectively provide?
**Answer:**
- Typically **at-most-once** in practice: you send once and either get a reply or an exception.
- You do not automatically retry, so you don’t provide at-least-once.

### 2) What happens if the request is lost?
**Answer:**
- Caller times out or fails to receive a reply and gets a communication exception.
- Operation may or may not have executed (uncertain in general).

### 3) What happens if the reply is lost?
**Answer:**
- Same: caller sees a timeout/communication failure, cannot know if server executed.

### 4) What happens if the server crashes after executing but before replying?
**Answer:**
- Caller sees failure; but the operation might have already taken effect (classic distributed uncertainty).

### 5) What makes “exactly-once” hard with crashes?
**Answer:**
- Because you need durable logging + duplicate detection + idempotency or transaction semantics across failures.

### 6) What is idempotency and why does it matter for retries?
**Answer:**
- An idempotent operation can be applied multiple times without changing the final result.
- Retrying is safe for idempotent ops (e.g., “set value”), risky for non-idempotent (e.g., “increment”).

### 7) Where would you store message IDs and results for duplicate filtering?
**Answer:**
- Server side: a durable table/log mapping `(client_id, msg_id) → result`.

---

## H. Name Service Behavior & Membership

### 1) Who calls `register()` and when? What does it return?
**Answer:**
- Each peer calls `register(type, address)` at startup.
- Returns an `(id, hash)` used later for ownership/auth on unregister.

### 2) Why do we need a `hash` for `unregister()`?
**Answer:**
- To prevent arbitrary peers from unregistering others (basic authenticity/ownership check).

### 3) What does `require_all(type)` return and why?
**Answer:**
- A list of registered peer addresses for that type → discovery for newcomers.

### 4) Why might a peer list only peers that existed before it started?
**Answer:**
- In this lab, peers typically query membership once at startup; old peers don’t auto-refresh.
- Full membership updates are part of later labs.

### 5) What is `check()` used for? Who calls it and why?
**Answer:**
- Name Service calls `check()` periodically to verify liveness.
- If no response, the peer is considered dead and removed from active set.

### 6) If `check()` fails, what should happen?
**Answer:**
- Name Service removes that peer from the active registry so others don’t contact a dead node.

### 7) How do join/leave/failure relate to “membership management”?
**Answer:**
- They are the core membership events.
- `register/unregister/check` is a simplified membership protocol (with liveness probing).

### 8) Similarity to Napster vs fully decentralized P2P?
**Answer:**
- Name Service is like Napster’s centralized index.
- Fully decentralized P2P would replace it with DHT/gossip/overlay routing.

---

## I. Data Representation Limits (practical restrictions)

### 1) What types can you safely send over your JSON-based ORB?
**Answer:**
- JSON primitives: numbers, strings, booleans, null, lists, dicts with JSON values.

### 2) Can you send arbitrary Python objects?
**Answer:**
- Not directly. You’d need custom serialization (e.g., convert to dict) and versioning rules.

### 3) How would you extend to support custom object serialization?
**Answer:**
- Define an encoding scheme: `{"__type__": "...", "fields": {...}}` and decode on the other side.
- Or switch to a richer protocol (pickle/protobuf), with safety tradeoffs.

### 4) What about object identity / references across processes?
**Answer:**
- Use object IDs/handles and a registry mapping IDs → actual objects on the server.

### 5) Why is “remote looks local” only an illusion?
**Answer:**
- Remote calls have latency and can partially fail.
- A local call can’t “half fail” due to the network.

---

## J. Demo deep-dive follow-ups (typical probing)

### 1) Show me where marshalling/unmarshalling happens.
**Answer:**
- Marshalling: Stub packs `{method,args}` into JSON.
- Unmarshalling: Request parses JSON into `(method,args)` and Stub parses reply JSON.

### 2) Show me where you dispatch method name → owner method.
**Answer:**
- In Request: `getattr(owner, method_name)` then `target(*args)`.

### 3) Minimal change to add a new remotely callable method?
**Answer:**
- Add a method to the owner class; no stub changes needed because stub is generic.

### 4) How would you add logging/tracing?
**Answer:**
- Log inbound request + outbound reply in Request.
- Log outbound call + inbound reply in Stub; optionally include a correlation ID.

### 5) How would you add timeouts safely?
**Answer:**
- Client: set socket timeout; treat as `CommunicationError`.
- Server: use time-bounded operations or worker pool; avoid blocking accept loop.

### 6) If peers call each other (not only Name Service), what changes?
**Answer:**
- Nothing fundamental: you already have stub/skeleton.
- You need a way to get the peer’s address (from Name Service) and create a Stub for it.

### 7) If Name Service is unavailable, what breaks? How to remove SPOF?
**Answer:**
- Discovery/registration breaks → newcomers can’t find peers reliably.
- Remove SPOF: replicate the registry, use leader election/consensus, or decentralized discovery (DHT/gossip).

### 8) How evolve toward decentralized P2P discovery?
**Answer:**
- Replace centralized Name Service with DHT (e.g., consistent hashing) or gossip membership + overlay routing.

---

## K. Quick rapid-fire (one-liner answers)

1) **Stub vs Skeleton?** — Stub sends calls; Skeleton receives and dispatches.  
2) **Marshalling vs Unmarshalling?** — Encode into bytes vs decode back into objects.  
3) **Why TCP helps but doesn’t solve partial failures?** — Reliable stream, but endpoints can crash and networks partition.  
4) **Access transparency?** — Same API style for local and remote.  
5) **Location transparency?** — No need to know host/port.  
6) **Dynamic invocation?** — Build call handling at runtime (e.g., `__getattr__`).  
7) **Idempotency?** — Repeating operation doesn’t change final outcome.  
8) **At-most-once?** — Operation executed zero or one time, no retries.  
9) **Maybe semantics?** — If failure, you can’t know whether it executed.  
10) **Membership/liveness checking?** — Track who is alive via probes/heartbeats.

