---
id: CP-065
type: capability
title: Walk a recursive chain with a bound
summary: Follow a next-step rule until a predicate stops it, with the seed excluded and a clean end when the chain runs out
date: 2026-12-10
status: current
---

# Walk a recursive chain with a bound

## Purpose

The developer traversing parent links or successive approximations uses this capability to follow a next-step rule without writing a while loop; without it, the walk mixes iteration, termination, and cycle handling in ad-hoc code.

---

The developer has a starting item and a rule that produces the next item, such as a parent link or the next approximation. The walk must yield each next item, stop on an explicit predicate, and end cleanly when the rule cannot produce another item.

**The request** is "keep applying the next-step rule until my condition says stop."

**The goal** is a bounded walk in which the seed is not yielded, the predicate is evaluated on the next item before it is yielded, and a chain that runs out ends cleanly.

**The observable outcome** is that the walk yields the items after the seed in order, stops before yielding the first item that fails the predicate, and returns an empty result when the rule raises `StopIteration` immediately.

1. The seed is never yielded.
2. The predicate is evaluated on the next item; a false result stops the walk before that item is yielded.
3. A rule that raises `StopIteration` ends the walk cleanly with no error.
4. Omitting the predicate leaves the walk unbounded unless the rule raises `StopIteration`; the caller can bound it with the standard library.
5. The caller owns cycle detection when the next-step rule can revisit an item.

**The evidence** is `packages/ext/tests/test_gen_ext.py::test_iterate`, `test_iterate_continue_when_stops_immediately`, `test_iterate_stop_iteration_terminated_next_func`, and `test_iterate_continue_when_none_infinite_bounded`; `packages/ext/tests/test_examples.py:52` (`test_gen_example_bounded_walk`) also runs `packages/ext/examples/gen_examples.py:8` (`doubling_stages`).

**Where it fits.** Chaining transformations over the yielded values is (Chain sequence transformations) `CP-063`; reshaping the result is (Reshape results between sequences and keyed records) `CP-064`.

**Where it strains.** The walk keeps no visited set, so a cycle is the caller's responsibility; it also does not materialize the result unless the caller asks for it.
