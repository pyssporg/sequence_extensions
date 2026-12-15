# 06-evolution — Evolution

This folder holds what might change, and why: open improvement candidates in `suggested/`, work selected for implementation in `selected/`, implemented improvement records in `implemented/`, and working plans in `plans/`. It never restates current state and never holds accepted decisions, which live in the owning leaf and the decision archive.

Idea to improvement to decision to task follows the change pipeline. A pain or risk with evidence becomes a scoped candidate; a candidate chosen for work enters selected with a plan; a decision record is required when a change alters the accepted baseline or spans layers and is filed with `bdf archive add <FILE>` into `packages/umbrella/docs/archive/archive.zip`. A task is concrete work from the accepted improvement or decision, and only tasks produce code changes. The owning layer adopts the verified state, and a completed improvement retires when archived with `bdf archive add <FILE> --deprecated`; the tree holds current state and open candidates only.

## How to read this folder

Enter through `INDEX.md`. The open improvements are the files in `suggested/` and `selected/`, and each header's status is the tracker. Implemented records sit in `implemented/` and are no longer tracked; working plans for selected improvements live in `plans/`, entered through `plans/INDEX.md`. The roadmap leaf holds direction pointers only.
