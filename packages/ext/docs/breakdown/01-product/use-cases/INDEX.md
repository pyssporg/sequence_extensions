---
title: Use cases
summary: The ext capability leaves — chain transformations, keyed reshaping, bounded walks
---

# Use cases

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **CP-063** [Chain sequence transformations](chain-sequence-transformations.md) — Keep, scale, compare, and reduce a result set in one readable chain; the input stays unchanged and empty results follow the documented contract
- **CP-064** [Reshape results between sequences and keyed records](reshape-results-between-sequences-and-keyed-records.md) — Tie parallel columns into keyed records, read one pair, invert, and render text without hand-written zip loops
- **CP-065** [Walk a recursive chain with a bound](walk-a-recursive-chain-with-a-bound.md) — Follow a next-step rule until a predicate stops it, with the seed excluded and a clean end when the chain runs out
- **CP-070** [Ask predicate and membership questions](ask-predicate-and-membership-questions.md) — Ask all/any, membership, and exactly-one questions over a list or mapping and get the documented not-found error, not a silent miss
- **CP-071** [Combine two result lists](combine-two-result-lists.md) — Take the shared or combined items of two lists with duplicates removed, in the caller's order and tolerating unhashable items
- **CP-072** [Merge and invert keyed maps](merge-and-invert-keyed-maps.md) — Chain, merge, and invert keyed records under an explicit conflict rule, and build a keyed record from a list
- **CP-073** [Aggregate a result set](aggregate-a-result-set.md) — Reduce a result set to its mean, extreme, or a caller's fold, with empty input reported as the documented error
- **CP-074** [Render and coerce for reports](render-and-coerce-for-reports.md) — Convert, filter by type, and join lists and keyed records into report text with the documented separators
<!-- pb:index:end -->
