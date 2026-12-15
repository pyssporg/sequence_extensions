# 01-product — futures product

The capabilities a caller needs from the futures library, stated in
user-observable terms: order steps by their dependencies, chain returned work,
bound and inspect a result, run a bounded attempt in a child process, keep
independent evaluations isolated and acyclic, rely on a shared dependency
running once, and decide what a failure does. Read before promising or changing
a `futures` capability, or when checking that a library feature has a real user
need behind it.

## How to read this folder

Enter through `INDEX.md`; each leaf or child folder owns one capability area.
The API contract is the futures reference document; how the library is built is
in the architecture layer.
