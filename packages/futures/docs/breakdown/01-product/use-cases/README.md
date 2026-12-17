# Use cases — futures capabilities

The capabilities a program calls directly through the futures library:
dependency-ordered evaluation, chained returned work, bounded inspection,
isolated acyclic evaluations, one shared dependency evaluated once, failure
ownership, graph-shape inspection, step lifecycle observation, per-step
attempt bounds, pre-bind argument adjustment, and seeing into the work a step
hands back.

## How to read this folder

Enter through `INDEX.md`; each leaf owns one capability and cites the tests
that prove it. The package's API contract stays in the futures reference
document beside this breakdown.

## During development

- A change cites the capability leaf it serves; a change that no leaf covers
  is either a missing capability or no user-visible change — decide which.
- A change that alters a promise named in a leaf edits the leaf in the same
  change, together with its evidence; new user-visible behaviour adds or
  extends a leaf and its citations.
- A leaf's evidence is the suite: the tests it cites must stay green, and
  the leaf and the tests change together.
- New leaves take the next free id; after adding or retiring a leaf, update
  the catalog mention in
  `/packages/umbrella/docs/breakdown/01-product/use-cases/catalog.md` and
  regenerate `INDEX.md` (`bdf registers`); never hand-edit the generated
  block.
- Cross-references between leaves cite ids (`CP-076`), never paths; a retired
  id appears in no leaf, README, INDEX, or catalog.
