# Shell — the flow-runner application

The standalone application category: `flow-runner` uses the core library and owns loading, selection, project root, exit codes, and job launch; the HPC recipe surface runs campaigns at a scheduler without integrating one. It adds no engine capability; those application concerns sit outside the core.

## How to read this folder

Enter through `INDEX.md`; the leaves state the shell entry point and running a flow at HPC through a recipe, and the core library contract lives in the flow package breakdown.
