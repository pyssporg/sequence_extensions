# Use cases — futures capabilities

The capabilities a program calls directly through the futures library, split
into three topic folders. `future/` owns one step: its result, direct execution,
attempt policy, observation, and input mutation. `graph/` owns relationships:
composition, declared and recorded shape, validation, traversal, and the failed
dependency behind a cancellation. `pool/` owns evaluation: scheduling, reuse,
returned-work resolution, failure-dependent and explicit cancellation, and
selective re-evaluation.

## How to read this folder

Enter through `INDEX.md` and choose the folder whose concern matches the
question. Open that folder's `INDEX.md`, then the leaf that owns the concern.
The package's API contract stays in the futures reference document beside this
breakdown.

## During development

- A change cites the capability leaf it serves; a change no leaf covers is
  either a missing capability or no user-visible change.
- A change that alters a promise in a leaf edits that leaf in the same change;
  tests proving it carry a trailing `# CP-xxx` comment linking each test to its
  leaf.
- New user-visible behaviour adds or extends a leaf and links its proving tests
  with a trailing `# CP-xxx` comment.
- Keep leaves standalone use cases with no evidence block, test path, or
  verification record; tests and the verification layer own proof.
- New leaves take the next free id; after adding or retiring a leaf, update the
  product catalog and regenerate `INDEX.md` with `bdf registers`; never
  hand-edit the generated block.
- Cross-references between leaves cite ids (`CP-076`), never paths; a retired
  id appears in no leaf, README, INDEX, or catalog.
