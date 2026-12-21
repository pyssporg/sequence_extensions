# Use cases — the GUI

The browser is presentation and a process boundary over the core; it does not own a second set of workflow capabilities. This folder holds the GUI capability leaves and records how the browser realizes the core use cases and its own behaviour where the core has no owner.

## Core use cases

| Order | Core use case | GUI realization |
|---|---|---|
| 1 | See a flow before it runs | (Prepare a run in the browser) `CP-038` shows the plan as a graph and expands a selected step to show inner work and provisional values. |
| 2 | See the settable inputs of a flow before a run | (Prepare a run in the browser) `CP-038` lists each flow input and exposed step value with type, default, and required mark; code-bound values stay protected with the reason. |
| 3 | Override an input for one node occurrence | (Prepare a run in the browser) `CP-038` edits one occurrence; siblings stay unchanged. |
| 4 | See an override's effect before the run | (Prepare a run in the browser) `CP-038` re-plans after a root-input edit and shows the new plan. |
| 5 | Set a flow's parameters outside the code | (Prepare a run in the browser) `CP-038` carries edited inputs and per-occurrence policy in the plan for the run; plan policy overrides a step's own declaration. |
| 6 | Run a campaign in parallel within a chosen budget | (Start a run and read its verdict) `CP-085` starts the prepared plan and waits for the run to finish; live attempts are in (Watch a run while it runs) `CP-062`. |
| 7 | Cancel a run | (Cancel a running job) `CP-087` hard-stops the job while other jobs and the server continue. |
| 8 | Save and load an inspection plan | (Prepare a run in the browser) `CP-038` exports and imports the plan document. |

## GUI-only behavior

- (Prepare a run in the browser) `CP-038` loads and selects a flow from the project root; the core has no loader.
- The log streams while the run runs, while the core makes the log complete when the run returns (Watch a run while it runs) `CP-062`.
- (Cancel a running job) `CP-087` hard-stops a running subprocess, and the server keeps serving.
- The project root can switch without a restart.

## How to read this folder

Enter through `INDEX.md`; the capability leaves own preparation, live progress, the verdict, and cancellation, and this page owns the mapping to the core.
