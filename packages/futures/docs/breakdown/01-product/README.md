# 01-product — futures product

The capabilities a caller needs from the futures library, stated in
user-observable terms: evaluate a dependency graph in dependency order, chain a
returned future, bound and inspect a result, decide what a failure does
(including dependent cancellation), inspect
a graph's static and resolved shape as readable text or plain data, observe a
step's lifecycle, declare a step's attempt bound, override one named input of a
built step, and re-evaluate only the changed step and its dependents. Read before promising or changing a `futures`
capability, or when checking that a library feature has a real user need behind
it.

## How to read this folder

Enter through `INDEX.md`; each leaf or child folder owns one capability area.
The API contract is the futures reference document; how the library is built is
in the architecture layer.
