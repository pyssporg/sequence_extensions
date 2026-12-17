# Use cases — futures capabilities

The capabilities a program calls directly through the futures library:
dependency-ordered evaluation `CP-066`, chained returned work `CP-067`, bounded
result inspection `CP-068`, failure and dependent-cancellation ownership
`CP-076`, graph-shape inspection with text
and plain data `CP-088`, step lifecycle observation `CP-089`, per-step attempt
bounds `CP-090`, overriding one named input of a built step `CP-091`, and
re-evaluating only the changed step and its dependents `CP-092`.

## How to read this folder

Enter through `INDEX.md`; each leaf owns one standalone capability promise and
does not name tests or cite test paths. The package's API contract stays in the
futures reference document beside this breakdown.

## During development

- A change cites the capability leaf it serves; a change that no leaf covers
  is either a missing capability or no user-visible change — decide which.
- A change that alters a promise named in a leaf edits the leaf in the same
  change; tests proving it carry a trailing `# CP-xxx` comment linking each
  test to its use-case leaf.
- New user-visible behaviour adds or extends a leaf and links its proving
  tests with a trailing `# CP-xxx` comment.
- Keep leaves standalone: no test names, test paths, or evidence paragraphs in
  leaf text.
- New leaves take the next free id; after adding or retiring a leaf, update
  the catalog mention in
  `/packages/umbrella/docs/breakdown/01-product/use-cases/catalog.md` and
  regenerate `INDEX.md` (`bdf registers`); never hand-edit the generated
  block.
- Cross-references between leaves cite ids (`CP-076`), never paths; a retired
  id appears in no leaf, README, INDEX, or catalog.
