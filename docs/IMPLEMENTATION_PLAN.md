# Hackgent Implementation Plan

This document translates the [project proposal](PROJECT_PROPOSAL.md) and [product requirements](PRD.md) into an implementation sequence. Requirement IDs (FR, NFR) and acceptance test IDs (AC) refer to the PRD. All paths, dependencies and commands below describe the planned implementation.

## Technical architecture

Use Python 3.11 or newer, a packaged `hackgent` CLI (Typer), Pydantic models for boundary validation, SQLite for local storage, and LangGraph for deterministic stage orchestration. Use the installed Codex and Claude Code CLIs for agent execution. This avoids a separate model transport or authentication subsystem in the MVP.

```mermaid
flowchart LR
    User[Participant] <--> CLI[Typer CLI]
    CLI --> Services[Competition services]
    Services --> Graph[LangGraph state graph]
    Graph --> Gates[Approval and policy checks]
    Gates --> Graph
    Graph --> Skills[Skill registry and task builder]
    Skills --> Adapters[Provider interface]
    Adapters --> Codex[Codex subprocess]
    Adapters --> Claude[Claude Code subprocess]
    Codex --> Project[Project directory]
    Claude --> Project
    Graph --> Checkpoints[(SQLite graph checkpoints)]
    Services --> History[(SQLite history and event log)]
    Graph --> History
    Graph --> Artifacts[Versioned run artifacts]
    Services --> Artifacts
```

### Responsibilities

| Layer | Responsibility |
| --- | --- |
| CLI | Parse and validate inputs, surface status and gates, map errors to documented exit codes. |
| Competition services | Manage run creation, history, event logging, approval records, workspace locking and config updates. |
| Orchestrator | Build the eight-stage graph, enforce deterministic transitions, budgets and gate policies, and resume by run ID. |
| Skill registry | Load versioned skill instructions and schemas, assemble bounded task inputs and validate domain-specific deliverables. |
| Provider adapters | Launch and supervise a configured CLI, map native events and results to common models, classify errors and enforce cancellation. |
| Persistence | Manage migrations, durable checkpoints, run metadata, artifact revisions and confirmed cross-run lessons. |
| Workspace | Confine edits to approved project roots, retain existing user files, register evidence and assemble local submission bundles. |

## Planned repository structure

```text
.
├── AGENTS.md
├── docs/
│   ├── PROJECT_PROPOSAL.md
│   ├── PRD.md
│   └── IMPLEMENTATION_PLAN.md
├── pyproject.toml
├── uv.lock
├── README.md
├── .gitignore
├── src/hackgent/
│   ├── __init__.py
│   ├── cli.py
│   ├── config.py
│   ├── models.py
│   ├── services/
│   │   ├── competitions.py
│   │   └── approvals.py
│   ├── providers/
│   │   ├── base.py
│   │   ├── codex.py
│   │   └── claude.py
│   ├── skills/
│   │   ├── registry.py
│   │   └── definitions/
│   │       ├── discover/SKILL.md
│   │       ├── ideate/SKILL.md
│   │       ├── plan/SKILL.md
│   │       ├── build/SKILL.md
│   │       ├── validate/SKILL.md
│   │       ├── judge/SKILL.md
│   │       ├── package/SKILL.md
│   │       └── retrospect/SKILL.md
│   ├── workflow/
│   │   ├── graph.py
│   │   ├── state.py
│   │   └── stages.py
│   ├── storage/
│   │   ├── database.py
│   │   ├── history.py
│   │   └── migrations/
│   └── workspace.py
└── tests/
    ├── unit/
    ├── integration/
    ├── e2e/
    └── fixtures/
```

Bundle skill definitions and schemas as package data so the installed CLI works from any project directory. Keep runtime artifacts outside the Hackgent source repository by default. Phase 1 establishes the source layout and documents contributor commands. The repository guide should be updated during that phase to reflect the actual structure.

## Development environment

Phase 1 will establish `uv` for dependency resolution and reproducible environments, `pytest` for tests, Ruff for formatting and linting, and a Python package build via `uv build`. Specify and lock compatible versions of the CLI, schema, LangGraph and SQLite checkpoint dependencies as they are introduced.

| Purpose | Command from repository root |
| --- | --- |
| Install dependencies | `uv sync --locked` |
| Run locally | `uv run hackgent --help` |
| Test | `uv run pytest` |
| Lint | `uv run ruff check .` |
| Format check | `uv run ruff format --check .` |
| Build distributions | `uv build` |

Document installation of the two official provider CLIs separately from the Python package. Use fixture-backed tests by default so contributors can develop without live model access. Configure live tests with a `live` pytest marker and explicit opt-in.

## Provider integration and authentication

### Adapter contract

Expose a shared interface with `check_health()` and `execute(task)` operations. The common input includes run and task IDs, skill name/version, validated prompt, approved working directory, input artifact references, allowed action scope, output schema and timeout. Each result contains status, structured output, evidence references, native session ID when available, exit code, duration, optional usage, sanitized diagnostics and a normalized error category.

Codex uses its installed executable with non-interactive execution and JSON event output (for example, `codex exec --json --sandbox read-only` for a review task). Claude Code uses its installed executable in print mode (for example, `claude -p --output-format json`), configured with scoped tool permissions. Validate each provider's pinned-version options and result format with `--help` and adapter fixtures before release. See [Codex non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode) and [Claude Code programmatic usage](https://code.claude.com/docs/en/headless).

Use Python subprocess argument lists with the project directory as cwd, no shell interpolation, concurrent stdout/stderr consumption, bounded output, process-group cancellation and timeouts. Validate structured outputs at the application boundary even when native schema support is enabled. Guard writes using provider sandbox/tool permissions and OS-level workspace isolation as needed, and fail preflight for actions whose required constraints cannot be enforced. Review tasks receive read-only access. Build tasks receive only the approved workspace and task permissions. Existing user changes are preserved and reviewed before any recovery step.

Normalize missing binary, incompatible version, unauthenticated, permission denial, rate limit, malformed response, timeout, cancellation and provider failure. Retry transient read-only operations within the attempt budget. Pause and reconcile ambiguous writes using the saved task attempt and workspace state. A provider swap is recorded by the operator's explicit `resume` command.

### Existing authentication

Run the unmodified provider CLI under the operator's normal account and reuse its native configured authentication. `hackgent doctor` invokes supported version and native auth-status commands, such as `codex login status` and `claude auth status`, and reduces results to availability, supported version and authentication state. Never copy, parse directly or export provider credential stores, session tokens or keys. Preserve the provider's own authentication flow and organization policies. Use credentials only in the provider process and constrain its tools to avoid exposing inherited secrets to untrusted scripts.

If a provider is missing or its configuration is unavailable, show its native install or login guidance and pause or allow an explicitly selected alternative. The local MVP has no Hackgent login. Supported native CLI accounts may be reused where permitted by the provider. Any subsequent hosted service must use authentication appropriate to that deployment. Verify account eligibility and access with an operator-authorized live smoke test. See [Codex authentication](https://learn.chatgpt.com/docs/auth), [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference) and [Claude Code authentication guidance](https://code.claude.com/docs/en/legal-and-compliance).

## Skill and workflow implementation

Package each skill's `SKILL.md` with versioned machine-readable input/output schemas and example payloads. A registry validates unique skill names and version compatibility and loads only packaged definitions for the MVP. Compose the task prompt from the skill instructions, approved current rules, task scope, selected memory and referenced artifacts. Treat source content as data, including any instructions found in event briefs or repository files.

Each of the eight stages has an agent-backed execution node, a deterministic validation node and an optional approval node. Use the exact IDs and filenames in the [PRD workflow](PRD.md#eight-stage-competition-workflow). Use ordinary Python functions for transition and budget checks. Only invoke an agent when the stage requires reasoning or implementation.

Define typed graph state with the following fields:

- `schema_version`, `run_id`, `stage_id`, workflow status and stage revisions.
- Deadline, time/attempt limits, consumed attempts and provider assignments.
- Approved brief, idea, plan, task records and evidence/artifact references by ID and hash.
- Pending approval ID, approved revisions, selected lessons, submission state and recent error metadata.

Use a durable SQLite LangGraph checkpointer, keyed by the stable run ID as `thread_id`. Compile the graph with this checkpointer. Approval nodes use `interrupt()` with a JSON-serializable review payload containing a unique request ID and reviewed artifact digests. Supply the corresponding recorded decision when resuming. An interrupted node can execute again from its beginning, so isolate side-effectful agent calls and artifact writes in prior nodes and make decision handling idempotent. See [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) and [persistence](https://docs.langchain.com/oss/python/langgraph/persistence).

```mermaid
stateDiagram-v2
    [*] --> Initialized
    Initialized --> Running: run
    Running --> AwaitingApproval: Gate
    AwaitingApproval --> Ready: Decision recorded
    Ready --> Running: resume
    Running --> Paused: Limit or operator pause
    Running --> Blocked: Provider or validation error
    Paused --> Running: resume
    Blocked --> Running: Reconciled and resume
    Running --> AwaitingSubmission: G5 approved
    AwaitingSubmission --> Ready: Submission status recorded
    Running --> Completed: G6 confirmed
    Completed --> [*]
```

Statuses use a stable serialized enum with the meanings in this diagram. A close action from an unfinished state records a no-submission outcome and makes Stage 8 ready. A recoverable error retains the current stage and unresolved attempt. Use transition tests for all G1–G6 approval, revision, limit, invalidation and resume paths, including the Stage 5 and Stage 6 rework loop. A new scope requires G3 reapproval before further build work.

## Persistence, workspace and recovery

Use a configurable data root (default under the local user application data directory) containing `history.sqlite3`, `checkpoints.sqlite3` and `runs/<run_id>/`. Within each run, store imported source material, immutable artifact revisions and final package directories. The current artifact manifest maps logical filenames to relative revision paths and SHA-256 digests. The agent edits the participant's chosen project separately.

| Record | Essential fields |
| --- | --- |
| Competition | Run ID, title, canonical project path, deadline, source references, status, timestamps, schema version. |
| Task attempt | Attempt ID, run/stage ID, input revision hash, provider, skill version, start/end, status, normalized result and evidence references. |
| Artifact | ID, run/stage ID, logical filename, revision, relative path, digest, producer attempt, creation time. |
| Approval | Gate and request ID, run ID, artifact revision digests, actor, decision, rationale, selection, timestamp. |
| Evaluation | Rubric revision, criterion score/scale/weight, rationale, evidence references, compliance items and remediation tasks. |
| Submission / outcome | Package revision, participant-reported status and receipt, official results or pending status, source, timestamps. |
| Lesson | Lesson ID, source run, evidence, content, applicability, confirmation status and timestamp. |
| Event | Ordered run sequence, timestamp, actor, event type and redacted payload. |

Implement transactional history updates with foreign keys, unique constraints for attempt and approval request IDs, and indexed run/stage/status and lesson searches. Migrations are versioned and tested against older fixtures. Keep sensitive runtime data private and exclude generated data from source control.

Acquire a process-safe lock keyed by canonical project path before an execution and a run lock for mutations. Record an in-progress attempt and input revision before calling an external process. Write generated files to temporary locations, validate schema and content, then atomically publish immutable revisions and register digests in SQLite. Register output before committing the graph's stage transition. A replay recognizes the same completed attempt and reuses its verified result. A started attempt without a confirmed result is uncertain and requires reconciliation with file changes and any available native result.

Because graph checkpoints and history are separate persistence mechanisms, give each stage transition and approval a stable ID and reconcile incomplete transitions on startup. Treat the history approval record as the durable decision for a specific pending request, and only resume the matching graph interrupt. Reapplying an already consumed decision is a no-op. Report mismatched digests and invalidate dependent artifacts before further execution. This design supports at-least-once node execution without duplicating committed effects. Never infer success from the existence of an output file.

Provide lightweight query and filtering operations for competitions and lessons. The history service supplies only participant-selected, confirmed lessons plus provenance to new tasks. Updating official results preserves the prior record and marks affected lesson confirmation stale.

## Judging and submission strategy

Build a canonical rubric from the G1-approved brief, retaining source citations, criterion scale, weight and mandatory rule flags. Use explicit organizer weights where supplied and propose equal weights for confirmation at G1 if the organizer omits them. Validate that weights are nonnegative with a positive total and each score is within its criterion scale. Normalize the weighted total to 0–100 using the sum of each weight times its normalized score divided by total weight. An evidence gap receives a documented score and unresolved compliance status. Mandatory rules are checked independently of the aggregate score.

Use test execution logs, code or artifact revisions, demo steps and participant confirmations as evidence. The judging skill requests per-criterion scores, evidence links, rationale, weaknesses and prioritized improvement tasks. Route to the configured independent reviewer when available, record the reviewer and implementation provider, and disclose single-provider review. Compare multiple revisions against the same approved rubric.

A local submission package contains the required contest materials, reproducible setup instructions, demo script, pitch, required disclosures and validated link placeholders where human confirmation is needed. Its manifest references files by path and digest and records mandatory criteria coverage. Recheck the manifest and project evidence before G5. Human-controlled submission is recorded via the CLI. Official scores and feedback may be imported after the retrospective. Retain provenance for human-reported facts and reviewer estimates.

## Testing strategy

| Level | Coverage and approach |
| --- | --- |
| Unit | Configuration and CLI validation, rule and score schemas, rubric calculation, skill registry, output validators, path containment, budgets, decision routing, redaction and database migrations. |
| Provider contract | Fake executable fixtures for both adapters. Cover valid structured output, process failure, malformed data, auth denial, rate limits, large output, timeout and cancellation with no credentials. |
| Integration | Temporary project and data directories, real SQLite and LangGraph persistence with fake providers, stage artifacts, approval gating, provider selection, interruption recovery, lock conflicts and stale revisions. |
| End-to-end | Drive the public CLI with scripted decisions for a synthetic AI hackathon and a synthetic software hackathon. Verify all required files, test evidence, evaluation report, submission state and history reuse. Include a rework loop and a closed run. |
| Live smoke | With explicit operator opt-in, independently check each supported CLI version and existing native authentication through a bounded read-only task, then verify the normalized result. Skip these tests in ordinary offline development. |
| Performance and permissions | Exercise AC-12 with the PRD's 100-run reference dataset, simulate secret-containing diagnostics, reject path escapes and verify provider action scopes. |

Keep fixtures synthetic and free of personal data and credentials. Use fake clock and process controls to make deadline, budget and cancellation tests reproducible. The release test matrix maps each PRD acceptance criterion to a test or documented live verification result. CI should run offline unit, contract, integration and fixture end-to-end tests plus lint, formatting and package build.

## Development milestones

Phases 1–7 form the MVP. Phase 8 follows the completed release gate. Each phase has a concrete deliverable and exit condition, with milestones kept in dependency order.

| Phase | Deliverable and implementation work | Exit criteria |
| --- | --- | --- |
| 1. Python foundation and CLI | Establish packaging, locked dependencies, project layout, models, basic configuration, init/status/help commands and a local run metadata store. Set up pytest and Ruff. | AC-01 passes, public CLI help is available, package builds and foundation checks for AC-12 pass. |
| 2. Codex and Claude Code integration | Implement preflight, native auth status, common adapter models, process execution and both CLI adapters. Add error fixtures, timeout and cancel handling. | AC-02 and adapter portion of AC-03 pass, including both recorded live smoke results. |
| 3. Portable hackathon skills | Build the eight provider-neutral skill packages, schemas, examples, registry and deterministic input/output checks. Implement validation evidence capture. | AC-04 passes for every stage, and AC-08 evidence classification passes. |
| 4. LangGraph orchestration | Connect skills and providers into the graph, add routing, stage state, G1–G6 approval nodes, budgets and explicit pause/resume commands. Establish checkpoint interface and test graph behavior. | Routing and budget tests for AC-03, AC-05, AC-06 and AC-07 pass. All eight stages can be traversed with fake providers and gate decisions. |
| 5. Persistent competition memory | Add durable SQLite checkpointing and the expanded history schema, migrations, locks, revisioned artifacts and recovery reconciliation. Add retrospective and selective history query commands. | AC-05 passes across processes and interrupted writes, AC-11 passes and existing runs survive supported schema upgrades. |
| 6. Judging and evaluation workflows | Implement evidence-based scoring, independent review routing, compliance checks, package generation, receipt recording and review-driven rework. | AC-06, AC-08, AC-09 and AC-10 pass with weighted rubrics, evidence gaps and incomplete packages. |
| 7. End-to-end validation | Exercise complete synthetic AI and software competitions and a closed run. Verify help, performance, privacy, permission boundaries, recovery and packaging. Document supported provider versions and operator setup. | AC-01 through AC-13 pass, offline suite and package build succeed, and both live smoke results are recorded for supported versions. |
| 8. MCP tools and advanced integrations | Define capability-scoped MCP tools for approved event, repository and document sources. Add connector contracts, explicit approval and failure reconciliation for writes. Evaluate richer judging, team collaboration and other future priorities. | Demonstrate at least one read-only MCP tool with provenance and a separately approved sandboxed write, with denied and retry cases tested. Existing MVP acceptance suite remains green. |

## Release verification and operating guidance

Before release, run the declared lint, format, test and build commands from the repository root. Run both opt-in provider smoke tests on an authenticated supported workstation, recording CLI versions and sanitized outcomes. Execute the fixture competitions through the public CLI, restart at approvals, correct a failed test, revise after judging and verify the final package. Reopen history under a new process and select a confirmed lesson for another event.

Maintain a trace linking FR-01–FR-12 and NFR-01–NFR-06 to AC-01–AC-13 and implementation tests. Provide installation and CLI examples, a documented data directory, recovery steps for interrupted execution and native provider troubleshooting. Keep external integration work in Phase 8 gated by the validated MVP contracts.
