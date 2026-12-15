# 01-product/use-cases — Use cases

This folder holds the cross-package use-case catalog and routes each capability group to the package breakdown that owns it: the ext helpers, the futures library, the flow library's execution, inspection, and planning journeys, the standalone `flow-runner` shell application, the headless run unit a host program calls, and the browser realization list.

The capability leaves themselves live in their package stores; the categories follow the delivery surface. The shell, headless, and GUI surfaces consume the library capabilities, and none adds a library capability. GUI-wide requirements stay in the GUI package.

## How to read this folder

Enter through `INDEX.md`; open the catalog leaf for the cross-package map, then follow its pointer to the package breakdown that owns a capability.
