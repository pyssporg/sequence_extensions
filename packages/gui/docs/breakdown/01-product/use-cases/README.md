# Use cases — the GUI

The browser is presentation and a process boundary over the core; it does not own a second set of workflow capabilities. This folder holds the GUI capability leaves and records how the browser realizes the core use cases and its own behaviour where the core has no owner.

## Core use cases

| Order | Core use case | GUI realization |
|---|---|---|
| 1 | See a flow before it runs | See the plan as a graph; resolve a selected node to expand its inner work and show provisional values. |
| 2 | See the settable inputs of a flow before a run | List every settable input with its type and default; code-bound values stay read-only. |
| 3 | Override an input for one node occurrence | Edit one occurrence; code-bound values stay read-only. |
| 4 | See an override's effect before the run | Auto-replan on a root-input edit and show the new plan. |
| 5 | Set a flow's parameters outside the code | Apply the edited plan to the run. |
| 6 | Execution use cases | Execute the selected flow; show the outcome. |
| 7 | Save and load an inspection plan | Export and import the plan document. |

## GUI-only behavior

- The browser loads and selects a flow from the project root; the core has no loader.
- The log streams while the run runs, while the core makes the log complete when the run returns (Watch a run while it runs) `CP-062`.
- The browser hard-stops a running subprocess, and the server keeps serving.
- The project root can switch without a restart.

## How to read this folder

Enter through `INDEX.md`; the capability leaves own the plan view and live progress, and this page owns the mapping to the core.
