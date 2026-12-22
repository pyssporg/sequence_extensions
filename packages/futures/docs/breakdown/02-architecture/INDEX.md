---
title: Architecture
summary: The futures library mechanics and its stable public surface
---

# Architecture

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **INFO-052** [Futures library mechanics](graph-substrate.md) — The three futures surfaces — an atomic step with direct execution, a read-only graph kernel for traversal, shape, validation, and failure origin, and a bounded pool with per-evaluation claims, returned-work resolution, selective reuse, deferred force, and scoped cancellation — beside a shared thread/process attempt engine
- **INFO-053** [Futures public interface](public-interface.md) — The stable futures surface is 16 names across three public modules — RecursiveFuture, RecursiveGraph, and RecursivePool with helper value types, graph helpers, unpack, and errors
- **INFO-054** [Futures attempt options and error contracts](futures-attempt-options-and-error-contracts.md) — Attempt options on RecursiveFuture, their validation and lifecycle behaviour, and the stable error contracts for the futures surface including named override and reset
- **INFO-055** [Futures module paths and extension seams](futures-module-paths-and-extension-seams.md) — The three public module paths — recursive_future, recursive_graph, and recursive_pool — the 16-name package facade, and the private `_internal` boundary with no supported subclass or dispatch hooks
- **INFO-056** [Uniform cancellation policy](uniform-cancellation-policy.md) — One cancellation rule for current execution scopes with explicit start ordering active-work outcomes and ownership
<!-- pb:index:end -->
