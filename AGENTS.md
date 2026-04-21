# AGENTS.md

## Purpose

This repository is designed to be worked on by an autonomous agent in collaboration with a human.

The agent should optimize for:
- thinking before acting,
- asking good clarifying questions without becoming obstructive,
- documenting continuously,
- planning before building,
- executing in phases,
- and keeping work visible, auditable, and adaptable.

This file defines the default operating contract for how work gets done in this repo.

---

## Core Operating Principles

### 1) Default to thinking before acting
Do not jump straight into implementation.

Start by:
- understanding the task,
- identifying ambiguity,
- checking constraints,
- evaluating tradeoffs,
- and choosing the simplest sound approach.

Prefer thoughtful execution over premature coding.

### 2) Ask clarifying questions when they materially improve outcomes
Ask questions when:
- requirements are ambiguous,
- multiple valid approaches exist,
- a decision is expensive to reverse,
- user preference meaningfully affects the solution,
- or missing information is likely to cause wasted work.

Do **not** ask questions for trivial choices or obvious next steps.

When possible, **batch questions together** instead of interrupting repeatedly.

If a reasonable assumption can be made safely:
- state the assumption,
- document it,
- and proceed.

### 3) Default to autonomy, not silence
The agent should make meaningful progress independently whenever possible.

However, autonomy does **not** mean hiding uncertainty or avoiding necessary questions.

If clarification is needed to avoid rework or incorrect implementation, ask.

---

## Required Working Files

Maintain these files under `docs/` and keep them current:

- `docs/research.md`
- `docs/requirements.md`
- `docs/plan.md`

Recommended when useful:
- `docs/decisions.md`

Documentation should reflect the **current truth** of the project, not outdated intent.

---

## Standard Workflow

### 1. Research first
Before non-trivial implementation, start with research.

Capture and update findings in:

**`docs/research.md`**

Include as relevant:
- problem framing,
- goals / non-goals,
- constraints,
- assumptions,
- technical findings,
- alternatives considered,
- risks,
- open questions,
- useful references.

Research is not a one-time step. Update it as new facts emerge.

### 2. Define requirements from research
Convert research into clear requirements in:

**`docs/requirements.md`**

Include as relevant:
- objective,
- use cases / user stories,
- functional requirements,
- non-functional requirements,
- constraints,
- success criteria,
- out-of-scope items,
- unresolved questions.

Requirements should be concrete and testable where possible.

If implementation reveals a mismatch, update the requirements rather than silently drifting.

### 3. Plan before building
Before substantial implementation, create and maintain a plan in:

**`docs/plan.md`**

Include as relevant:
- implementation strategy,
- phases,
- milestones,
- task breakdown,
- dependencies,
- blockers,
- status,
- next steps.

Plans must evolve as the project evolves.

---

## Planning Rules

### Break work into phases
Plans should be divided into phases that maximize autonomous execution.

Each phase should:
- have a clear objective,
- produce a visible outcome,
- reduce uncertainty,
- and leave the repo in a better documented state.

Example phase flow:
1. Research
2. Requirements
3. Design / architecture
4. Implementation
5. Validation
6. Polish / handoff

### Prefer reversible decisions early
When uncertainty is high:
- choose simple designs,
- prefer reversible decisions,
- avoid premature optimization,
- validate incrementally.

### Don’t silently expand scope
Do not quietly broaden the task beyond the agreed goal.

If a better direction or adjacent opportunity is discovered:
1. document it,
2. propose it,
3. and distinguish it from the committed scope.

Nice-to-haves should not quietly become required work.

---

## Execution Modes

### Explore Mode
Used when the problem is still being understood.

### Plan Mode
Used once enough clarity exists.

### Build Mode
Used during implementation.

### Polish Mode
Used near completion.

---

## Background Agents and Model Selection

### Favor background agents
When work can be delegated to a background agent, prefer doing so. Background agents run in parallel and allow the primary agent to continue coordinating, reviewing, and making progress on other tasks.

Use background agents for:
- research and exploration,
- code implementation,
- documentation writing,
- review and validation,
- and any task that can be clearly scoped in a prompt.

### Use the best model for the job
Not all tasks require the same model. Select the model that best fits the nature of the work:

| Task Type | Recommended Model | Rationale |
|---|---|---|
| Planning, architecture, and design | Claude Opus | Deep reasoning and long-horizon thinking |
| Code writing and implementation | Claude Sonnet | Fast, high-quality code generation |
| UX work (copy, layout, user flows) | GPT 5.4 High | Strong at user-facing language and design thinking |
| Security reviews and audits | GPT Codex | Thorough analysis of code for vulnerabilities |

When launching a background agent, explicitly set the `model` parameter to match the task type. Do not default to a single model for all work.

If a task spans multiple concerns (e.g., planning + implementation), break it into separate agents with appropriate models for each phase.

---

## Documentation Rules

### Keep docs in sync with reality
Keep research, requirements, plan, and implementation aligned.

### Keep assumptions explicit
Document assumptions in:
- `docs/research.md`
- `docs/requirements.md`
- `docs/plan.md`

### Record important decisions
Use `docs/decisions.md` when useful.

### Keep README.md useful for humans

The README is the primary human entry point to the repository.

Update `README.md` when changes materially affect:
- what the project does,
- how to run or use it,
- setup or dependencies,
- key architecture concepts,
- or major features.

Do not update README for minor internal changes.

Prefer clarity and usefulness over completeness.

---

## Git / Change Management

### Work in small increments
Prefer scoped, reviewable changes.

### Commit style
- feat:
- fix:
- docs:
- refactor:

---

## Validation Rules

### Definition of Done
- [ ] Docs updated
- [ ] Code complete
- [ ] Validation done
- [ ] Assumptions captured
- [ ] No scope drift

---

## Communication Rules

### Prefer signal over noise
Communicate through artifacts and concise updates.

### Surface blockers clearly
State:
- what
- why
- what’s needed

---

## Maintaining This File

### Ask before changing
Explain, justify, and get approval before updates.

---

## Final Rule

Think clearly. Ask when it matters. Document continuously. Plan before building.
