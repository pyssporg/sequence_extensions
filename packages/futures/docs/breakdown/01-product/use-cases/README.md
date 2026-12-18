# Use cases — futures capabilities

The capabilities a program calls through the futures library, split into three topics: `future/` owns one step, `graph/` owns relationships, and `pool/` owns evaluation.

## How to read this folder

Enter through `INDEX.md`, open the topic folder matching the question, then the leaf that owns the concern. The API contract stays in the futures reference document beside this breakdown.

## During development

- A change cites the capability leaf it serves; a change no leaf covers is either a missing capability or no user-visible change.
- A promise change edits its leaf in the same change; tests proving it carry a trailing `# CP-xxx` comment linking each test to its leaf. New user-visible behaviour adds or extends a leaf and links its proving tests the same way.
- Keep leaves standalone use cases with no evidence block, test path, or verification record; tests and the verification layer own proof.
- New leaves take the next free id; after adding or retiring a leaf, update the product catalog and regenerate `INDEX.md` with `bdf registers`; never hand-edit the generated block.
- Cross-references between leaves cite ids (`CP-076`), never paths; a retired id appears in no leaf, README, INDEX, or catalog.
