# GUI — core use cases realized in the browser

The browser is presentation and a process boundary over the core; it does not own a second set of workflow capabilities. This folder lists the core use cases the GUI must realize and the GUI-only behavior that has no core owner. Its capability leaves are (See the plan as a simple graph) `CP-038`, which owns presentation, plus the browser journey (Watch a run while it runs) `CP-062`.

## Core use cases

| Order | Core use case | GUI realization |
|---|---|---|
| 1 | (See a flow before it runs) `CP-031` | Draw the plan as a simple graph. |
| 2 | (Extract what a flow can be tuned with) `CP-032` | Show root inputs and unbound node parameters. |
| 3 | (Override an input for one node occurrence) `CP-033` | Edit one occurrence; code-bound values stay read-only. |
| 4 | (See an override's effect before the run) `CP-034` | Re-evaluate and show the new plan. |
| 5 | (Set a run's parameters outside the code) `CP-026` | Apply the edited plan to the run. |
| 6 | Execution use cases `CP-016`..`CP-027`, `CP-029`, `CP-030` | Execute the selected flow; show the outcome (`CP-024`). |
| 7 | (Save and load an inspection plan) `CP-055` | Export and import the plan document. |

## GUI-only behavior

- Load and select a flow from the project root; the core has no loader.
- Stream the log while the run runs; `CP-020` makes the log complete when the run returns (Watch a run while it runs) `CP-062`.
- Hard-stop a running subprocess; run cancellation is `CP-056`, and the server keeps serving.
- Switch the project root without a restart.

## How to read this folder

Enter through `INDEX.md`; `CP-038` owns the simple plan view, `CP-062` owns live progress, and this list owns the mapping to the core.
