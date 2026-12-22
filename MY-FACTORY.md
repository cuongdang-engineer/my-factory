# My Factory

A team of AI agents that takes a feature from idea to merged code.

Each agent has one job:
- Write the spec
- Build it
- Review it
- Approve it

## Overview

```mermaid
flowchart LR
    Spec[Spec Writer] --> Builder
    Builder --> Reviewer
    Reviewer --> Builder
    Reviewer --> Approver
```
