# Unsaved-changes guard

The guard in `app/state.blood` (`Pend`, `State.dirty()`, `Msg.GuardSave/GuardDiscard/GuardCancel`, `CloseReq`) is modelled as a four-state chart in `app/guard_spec_tests.blood`: **Clean**, **Dirty**, **Prompting** (holding an Open, New, Back, Fwd or Quit) and **Quitting**. The `verify` explorer walks the whole model (42 states including a ghost edit count and note id) and proves that edits only vanish through a successful Save or an explicit Discard, that Quit from Dirty always prompts first, that Cancel always returns to Dirty with the same note and edits, and that every state is reachable with no dead end other than Quitting. A conformance test drives the real `State.update` through random event sequences and checks it matches the model at every step. The diagram below is generated from the model (`verify.Spec.render_statechart`); `docs/guard.mmd` holds the same text and a test fails if it drifts. Modelled quirks: while a prompt is open, Open/New/Quit replace the pending action, Back/Fwd are ignored, and a failed Save keeps the prompt open with the edits intact (it does not fall back to Dirty).

```mermaid
stateDiagram-v2
    %% suite: guard
    %% verdict: PROVED guard (42 states, 432 edges, depth 6)
    state "Clean" as Clean
    state "Dirty" as Dirty
    state "Prompting" as Prompting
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
    Dirty --> Dirty : Edit
    Dirty --> Clean : Save
    Dirty --> Dirty : SaveFail
    Dirty --> Prompting : Open
    Dirty --> Prompting : New
    Dirty --> Prompting : Back
    Dirty --> Prompting : Fwd
    Dirty --> Prompting : Quit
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
    Prompting --> Quitting : Save
    Prompting --> Quitting : PromptSave
    Prompting --> Quitting : PromptDiscard
    Quitting --> [*]
```
