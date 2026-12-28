# Unsaved-changes and changed-on-disk guard

The guard in `app/state.blood` (`Pend`, `State.clash`, `State.dirty()`, `Msg.GuardSave/GuardDiscard/GuardCancel/Overwrite/Reload`, `CloseReq`) is modelled as a five-state chart in `app/guard_spec_tests.blood`: **Clean**, **Dirty**, **Prompting** (unsaved changes, holding an Open, New, Back, Fwd or Quit), **Conflict** (a save found the file changed on disk; it may hold one of those, or nothing after a plain Cmd+S) and **Quitting**. The `verify` explorer walks the whole model (153 states including a ghost edit count, note id and whether the file has changed on disk) and proves that:

- edits only vanish through a successful Save or Overwrite, or an explicit Discard or Reload;
- a file changed by someone else is only written over by Overwrite, and Overwrite prompts again if the file moved since the prompt was drawn;
- Cancel, from either prompt, returns to Dirty with the same note and edits;
- Quit from Dirty always prompts first;
- every state is reachable, and Quitting is reachable from all of them.

A conformance test drives the real `State.update` (and really rewrites the files) through random event sequences and checks it matches the model at every step. The diagram below is generated from the model (`verify.Spec.render_statechart`); `docs/guard.mmd` holds the same text and a test fails if it drifts.

Modelled quirks: while a prompt is open, Open/New/Quit replace the pending action, Back/Fwd are ignored, and a failed Save keeps the prompt open with the edits intact (it does not fall back to Dirty). A conflict found on a note with no edits marks it unsaved, so that Cancel keeps the only copy of that text. Not modelled: a deleted or unreadable file (covered by `app/clash_tests.blood`), and the window between the save's read and its rename, which is not closed.

```mermaid
stateDiagram-v2
    %% suite: guard
    %% verdict: PROVED guard (153 states, 1806 edges, depth 9)
    state "Clean" as Clean
    state "Dirty" as Dirty
    state "Prompting" as Prompting
    state "Conflict" as Conflict
    state "Quitting" as Quitting
    [*] --> Clean
    Clean --> Dirty : Edit
    Clean --> Clean : Save
    Clean --> Clean : SaveFail
    Clean --> Clean : Open
    Clean --> Clean : New
    Clean --> Clean : Back
    Clean --> Clean : Fwd
    Clean --> Quitting : Quit
    Clean --> Clean : DiskChange
    Dirty --> Dirty : Edit
    Dirty --> Clean : Save
    Dirty --> Dirty : SaveFail
    Dirty --> Prompting : Open
    Dirty --> Prompting : New
    Dirty --> Prompting : Back
    Dirty --> Prompting : Fwd
    Dirty --> Prompting : Quit
    Dirty --> Dirty : DiskChange
    Clean --> Conflict : Save
    Prompting --> Prompting : Edit
    Prompting --> Clean : Save
    Prompting --> Prompting : SaveFail
    Prompting --> Prompting : Open
    Prompting --> Prompting : New
    Prompting --> Prompting : Back
    Prompting --> Prompting : Fwd
    Prompting --> Prompting : Quit
    Prompting --> Clean : PromptSave
    Prompting --> Prompting : PromptSaveFail
    Prompting --> Clean : PromptDiscard
    Prompting --> Dirty : PromptCancel
    Prompting --> Prompting : DiskChange
    Prompting --> Quitting : Save
    Prompting --> Quitting : PromptSave
    Prompting --> Quitting : PromptDiscard
    Dirty --> Conflict : Save
    Conflict --> Conflict : Edit
    Conflict --> Conflict : Save
    Conflict --> Conflict : SaveFail
    Conflict --> Conflict : Open
    Conflict --> Conflict : New
    Conflict --> Conflict : Back
    Conflict --> Conflict : Fwd
    Conflict --> Conflict : Quit
    Conflict --> Conflict : DiskChange
    Conflict --> Clean : Overwrite
    Conflict --> Clean : Reload
    Conflict --> Dirty : ConflictCancel
    Prompting --> Conflict : Save
    Prompting --> Conflict : PromptSave
    Conflict --> Quitting : Overwrite
    Conflict --> Quitting : Reload
    Conflict --> Conflict : Overwrite
    Quitting --> [*]
```
