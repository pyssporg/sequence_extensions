# Use cases — futures capabilities

The capabilities a program calls directly through the futures library:
dependency-ordered evaluation `CP-066`, chained returned work `CP-067`, bounded
result inspection `CP-068`, independent evaluation isolation `CP-069`, failure
and dependent-cancellation ownership `CP-076`, graph-shape inspection with text
and plain data `CP-088`, step lifecycle observation `CP-089`, per-step attempt
bounds `CP-090`, and named override with selective subtree re-run `CP-091`.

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
