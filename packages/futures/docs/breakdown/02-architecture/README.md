# 02-architecture — futures architecture

The futures library and its public surface: how callbacks schedule a bounded
thread pool, how a pool schedules and cancels work without owning nodes, how a
child process is bounded, and which names a caller may rely on. Read before
changing scheduling, lifetime, cancellation, or returned-work resolution behaviour, or before
adding, removing, or re-exporting a public futures name.

## How to read this folder

Enter through `INDEX.md`; each leaf owns mechanics, public interface, attempt
options and errors, or module paths and extension seams. Per-method signatures,
parameters, returns, and raises live in the futures reference document;
capabilities live in `01-product/`; implementation and verification facts live
in the package breakdown root.
