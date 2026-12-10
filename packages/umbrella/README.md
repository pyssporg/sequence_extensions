# sequence-extensions-flow (umbrella)

The umbrella distribution installs the four section packages and provides the
root `sequence_extensions` facade:

- `sequence-extensions-ext` — `sequence_extensions.ext`
- `sequence-extensions-graph` — `sequence_extensions.graph`
- `sequence-extensions-engine` — `sequence_extensions.flow`
- `sequence-extensions-runner` — `sequence_extensions.flow_runner`

Install `sequence-extensions-flow[gui]` to add `seq_ext_gui`. The base install
stays zero-dependency. See the repository `README.md` for usage.

## Reference

- [Umbrella reference](docs/reference.md) — root facade, package layout, and exports.

## Breakdown

- [Product breakdown](/packages/umbrella/docs/breakdown/README.md)
