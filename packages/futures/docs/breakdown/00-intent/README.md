# 00-intent — futures intent

Why `futures` exists, who it serves, and what it refuses to become: the
composition and bounded-attempt gaps that `concurrent.futures` leaves to the
caller, the two users, the zero-dependency and one-way-import commitments, and
the out-of-scope concerns. Read it before proposing a futures change that
alters the package's scope or judging whether a request belongs in `futures`,
in `ext`, or outside both.

## How to read this folder

Enter through `INDEX.md`; the leaf there owns the intent. What a caller must be
able to do lives in `01-product/`, how the library is built lives in
`02-architecture/`, and the package API contract is the futures reference
document beside this breakdown.
