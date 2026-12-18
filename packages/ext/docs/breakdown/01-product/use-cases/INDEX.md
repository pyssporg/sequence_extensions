---
title: Use cases
summary: The ext capability leaves — chain transformations, keyed reshaping, bounded walks
---

# Use cases

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-063** [Chain sequence transformations](chain-sequence-transformations.md) — Keep, scale, compare adjacent values, and summarize a result set in one chain; the input stays unchanged and empty results follow the documented contract
- **CP-064** [Reshape results between sequences and keyed records](reshape-results-between-sequences-and-keyed-records.md) — Tie parallel columns into keyed records and read one entry by key without hand-written index loops; a length mismatch is reported before any partial record
- **CP-065** [Walk a recursive chain with a bound](walk-a-recursive-chain-with-a-bound.md) — Follow a next-step rule until a predicate stops it, with the seed excluded and a clean end when the chain runs out
- **CP-070** [Ask predicate and membership questions](ask-predicate-and-membership-questions.md) — Ask whether every item passes, some item passes, a value is present, a set is empty, or exactly one item matches, with a missing match reported rather than silently missed
- **CP-071** [Combine two result lists](combine-two-result-lists.md) — Take the shared or combined items of two result lists with duplicates removed, in the caller's order, including nested items
- **CP-072** [Merge and invert keyed maps](merge-and-invert-keyed-maps.md) — Merge several keyed records under an explicit conflict rule, invert one for reverse lookup, and build a keyed record from a list
- **CP-073** [Aggregate a result set](aggregate-a-result-set.md) — Summarize a result set as its mean, an extreme, or a caller's fold, with empty input reported as an error rather than a placeholder
- **CP-074** [Render and coerce for reports](render-and-coerce-for-reports.md) — Convert, filter by type, and join lists and keyed records into report text with the documented separators
<!-- pb:index:end -->
