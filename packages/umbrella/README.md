# sequence-extensions-flow (umbrella)

The umbrella distribution installs the four section packages and provides the
root `sequence_extensions` facade: it exists for one install and one import root
over the five packages it ties together.

- `sequence-extensions-ext` — `sequence_extensions.ext`
- `sequence-extensions-futures` — `sequence_extensions.futures`
- `sequence-extensions-engine` — `sequence_extensions.flow`
- `sequence-extensions-runner` — `sequence_extensions.flow_runner`

The split between those packages is an internal concern, not something the
caller configures; the layer order and the one-way rule live in
[`docs/architecture.md`](/docs/architecture.md).

Install `sequence-extensions-flow[gui]` to add `seq_ext_gui`. The base install
stays zero-dependency. See the repository `README.md` for usage.

## Reference

- [Umbrella reference](docs/reference.md) — root facade, package layout, and exports.

## Breakdown

- [Product breakdown](/packages/umbrella/docs/breakdown/README.md)
