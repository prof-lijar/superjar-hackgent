# Hackgent Product Requirements Document

## Product goals and scope

Hackgent helps competitors complete a rules-compliant, demoable AI or software hackathon project, using Codex and Claude Code under human-directed orchestration. It converts a competition brief and a project workspace into an approved plan, implementation evidence, a rubric-based evaluation, a submission package and persistent learning.

The [project proposal](PROJECT_PROPOSAL.md) describes the vision and success measures. The [implementation plan](IMPLEMENTATION_PLAN.md) maps the requirements below to development phases and tests. The requirements in this document define the MVP.

### MVP boundaries

- Local Python CLI, one competition run per workspace, a single active repository writer and multiple stored competition histories.
- Eight resumable stages, a provider adapter for each of Codex and Claude Code, reusable skills, mandatory approval gates and configurable time and attempt budgets.
- Locally supplied rules, judging rubric, project files and other supporting material. The participant supplies source files or copies relevant event content and confirms interpreted requirements.
- Local code editing, testing, evidence-based evaluation, submission material preparation and recording of actual outcomes.
- The participant performs external publication and submission and records the result. Automated external integrations, a hosted multi-user service, graphical dashboards and fine-tuned models are future work.

## Personas and journeys

| Persona | Primary need | Journey |
| --- | --- | --- |
| Solo participant | Make good decisions and ship under time pressure. | Initialize the event, confirm rules and idea, approve a build plan, monitor execution, review the result, package and submit. |
| Team technical lead | Keep agents and teammates aligned on a feasible demo. | Import the existing repository, confirm scope, inspect test results, resolve review findings and approve deliverables. |
| Presentation lead | Provide a convincing, verifiable pitch. | Inspect the rubric and current evidence, review the demo script and submission checklist, then record feedback. |
| Returning competitor | Apply useful past experience. | Search prior runs, select relevant lessons for the new event and record the new outcome after judging. |

## Eight-stage competition workflow

Each stage is a portable skill with a versioned instruction file and a structured input and output contract. Stage IDs, output filenames and skill names are stable interfaces. Generated artifacts live under the run's artifact directory. Each filename below refers to that directory.

| ID and stage | Skill | Inputs and activity | Required output | Gate |
| --- | --- | --- | --- | --- |
| 1. Discover | `discover` | Read supplied rules, deadline, team constraints and rubric. Record sources, mandatory requirements, prohibited actions and ambiguities. | `brief.json` | G1 rules |
| 2. Ideate | `ideate` | Compare at least three plausible concepts against impact, rubric alignment, feasibility, differentiation and available time. | `ideas.json` | G2 idea |
| 3. Plan | `plan` | Define the selected concept, demo path, architecture, prioritized tasks, acceptance checks, time allocation and dependencies. | `plan.json` | G3 plan |
| 4. Build | `build` | Implement approved tasks in the project workspace, record edits and commands, track progress and blockers. | Project changes and `build.json` | Conditional scope gate |
| 5. Validate | `validate` | Run approved tests and demo checks, trace results to requirements and record failures and gaps. | `validation.json` | Conditional rework |
| 6. Judge | `judge` | Assess the current build against each rubric criterion, ground scores in evidence, rank improvement opportunities and check rule compliance. | `evaluation.json` | G4 readiness |
| 7. Package | `package` | Prepare the README, pitch/demo script, disclosures, links/placeholders and submission-specific files and check every required deliverable. | `submission/manifest.json` and packaged files | G5 submission |
| 8. Retrospect | `retrospect` | Record submission status, official results if available, feedback, time spent and lessons. | `retrospective.json` | G6 lessons |

```mermaid
flowchart TD
    Start([Initialize competition]) --> D[1 Discover]
    D --> G1{Approve rules}
    G1 -->|Revise| D
    G1 -->|Approve| I[2 Ideate]
    I --> G2{Select idea}
    G2 -->|Revise| I
    G2 -->|Approve| P[3 Plan]
    P --> G3{Approve plan}
    G3 -->|Revise| P
    G3 -->|Approve| B[4 Build]
    B --> V[5 Validate]
    V -->|Fix blocking issues| B
    V -->|Evidence recorded| J[6 Judge]
    J --> G4{Accept readiness}
    G4 -->|Revise implementation| B
    G4 -->|Revise scope| P
    G4 -->|Approve| K[7 Package]
    K --> G5{Approve package}
    G5 -->|Revise| K
    G5 -->|Approve| U[Participant submits or records no submission]
    U --> R[8 Retrospect]
    R --> G6{Confirm lessons}
    G6 -->|Revise| R
    G6 -->|Approve| End([Complete])
```

An operator can stop or pause a run at any stage. Time or attempt exhaustion pauses rework and prompts an explicit decision about time, scope or whether to close the competition without submission. Closing without submission routes to Stage 8, with unfinished stages recorded as such.

## Functional requirements

| ID | Requirement |
| --- | --- |
| FR-01 | Initialize a competition with a unique run ID, title, deadline including timezone, rules file and canonical project directory. Import source material with a checksum. Provide status without calling either agent. |
| FR-02 | Detect installed provider binaries, supported versions and authentication status. Use the operator's existing native CLI authentication. Report missing, unauthenticated or unsupported providers and give native setup guidance. |
| FR-03 | Execute either provider through a common task/result contract. Support Codex and Claude Code as configurable primary and reviewer, with native permission settings, timeout, cancellation and normalized errors. A provider swap after a failure requires an explicit operator choice. |
| FR-04 | Execute the eight named skills using the current approved brief, earlier results and selected history. Validate required inputs and outputs, record the skill version and link every stage result to source artifacts. |
| FR-05 | Checkpoint stage transitions and approval waits. Reopen the run after a restart and resume from persisted state. Prevent simultaneous writers to a run or project and reconcile uncertain interrupted writes before attempting them again. |
| FR-06 | Present every approval request with the proposal, artifact references and changes, risks, allowed decisions and consequences. Persist decisions with actor, timestamp, rationale and artifact hashes. Invalidate dependent approvals when their reviewed content changes. |
| FR-07 | Track project tasks, time remaining, configured attempt and duration limits, and provider usage metadata when available. Pause when a deadline or budget is reached. New implementation activity after the event deadline requires an explicitly revised deadline or recorded permitted extension. Retrospectives may run after the deadline. |
| FR-08 | Validate the project using approved build, test and demo commands. Capture command, exit status, timestamp and evidence. Distinguish verified results, failed checks and unverified claims. |
| FR-09 | Produce an evaluation report covering every approved rubric criterion and mandatory rule. Score using explicit criterion scales and weights, cite evidence, flag gaps and generate prioritized remediation. Prefer a reviewer distinct from the implementation provider. |
| FR-10 | Build a local submission package and manifest mapping every required deliverable to a validated local file or participant-confirmed external URL. Block G5 approval on unmet mandatory rules or missing required deliverables. Record approved package hash and participant-reported submission status, timestamp and optional receipt. |
| FR-11 | Persist competition history across runs, including brief, decisions, artifacts, evaluation, submission status, official results when provided, and confirmed lessons. Offer searchable listing and selective history reuse. |
| FR-12 | Surface current stage, progress, pending approval, blockers, provider attempts and last error through human-readable and machine-readable status. Keep a redacted local event trail. |

## Agent skills and CLI commands

A skill is a provider-neutral Markdown instruction file with a unique name, version, stage, input references, expected structured output, permitted actions and completion checks. The eight skills in the workflow table compose common contest reasoning while each provider adapter handles its own invocation format. Skills include instructions to cite source material, call out uncertainty, avoid invented evidence and respect the approved scope and tool permissions.

The proposed CLI interface uses run IDs explicitly. A gate instance has a unique request ID (for example, `G1-r1`) returned by status. Each decision must reference that pending request ID and its recorded artifact revision. Commands with a provider argument accept `codex` or `claude`. Options in brackets are optional. File paths may be absolute or relative to the caller's working directory.

| Command | Behavior |
| --- | --- |
| `hackgent doctor [--provider PROVIDER]` | Check environment, supported provider version, authentication and writable local storage. Redact credential details. |
| `hackgent init --name NAME --rules FILE --deadline ISO_DATETIME --project PATH [--primary PROVIDER] [--reviewer PROVIDER]` | Create run and import brief, output ID. Defaults to Codex primary and Claude reviewer. Existing project files are preserved. |
| `hackgent run RUN_ID [--max-minutes N] [--max-attempts N]` | Start or continue an eligible run until the next gate, blocker, limit or completion. Default per invocation is 30 minutes and 3 attempts per stage. An attempt includes an agent execution and validation of its result. |
| `hackgent status RUN_ID [--json]` | Inspect current stage, deadline, progress, remaining budget, approval request and artifact paths. |
| `hackgent approve RUN_ID REQUEST_ID --reason TEXT [--selection IDEA_ID]` | Record approval of the presented artifact revision. G2 requires an idea ID. |
| `hackgent revise RUN_ID REQUEST_ID --reason TEXT [--stage STAGE_ID]` | Record requested changes and choose permitted rework route. G4 defaults to Stage 4 and permits Stage 3 for scope changes. |
| `hackgent resume RUN_ID [--primary PROVIDER] [--reviewer PROVIDER] [--max-minutes N] [--max-attempts N]` | Resume a paused or reviewed run. Apply explicit provider or budget changes with an audit event. |
| `hackgent pause RUN_ID` | Request a cooperative stop and persist status. Ctrl+C takes the same recovery path. |
| `hackgent deadline RUN_ID --deadline ISO_DATETIME --reason TEXT` | Record a participant-confirmed deadline update, retaining the previous deadline and reason. |
| `hackgent submitted RUN_ID --status submitted\|not-submitted [--receipt TEXT]` | After G5, record the human-performed submission outcome and make the retrospective eligible. |
| `hackgent close RUN_ID --reason TEXT` | Close an unfinished competition without submission, recording skipped work and enabling retrospective. |
| `hackgent result RUN_ID --file FILE` | Add participant-supplied official results or judging feedback to the history, with source and timestamp. |
| `hackgent history list [--query TEXT] [--json]` | Search previous competitions and confirmed lessons locally. |
| `hackgent history show RUN_ID [--json]` | Display timeline, confirmed lessons, artifact references and known outcomes. |
| `hackgent history use RUN_ID --from SOURCE_RUN_ID --lesson LESSON_ID` | Select a confirmed source lesson for the current run. Record provenance and recheck applicability against current rules before using it. |

Mutating decisions are separate from execution. An approval or revision records the decision and `resume` executes the eligible next step. An accepted pause, pending gate or completed run returns exit code 0 with the corresponding state. Invalid input returns 2, blocked execution returns 3 and unexpected failure returns 1. Machine-readable output is JSON on stdout when `--json` is requested, with diagnostic text on stderr.

Example journey (the IDs are illustrative):

```bash
hackgent doctor
hackgent init --name "Weekend AI Challenge" --rules rules.md \
  --deadline 2027-01-10T18:00:00+09:00 --project ./demo
hackgent run run-123
hackgent status run-123
hackgent approve run-123 G1-r1 --reason "Confirmed against organizer brief"
hackgent resume run-123
hackgent approve run-123 G2-r1 --selection idea-2 --reason "Fits rubric and time"
hackgent resume run-123
```

## Human approval checkpoints

| Gate | Participant reviews | Requirement to proceed |
| --- | --- | --- |
| G1 | Cited rules, rubric, deadline and unresolved interpretations | Confirm every mandatory rule and resolve eligibility-critical ambiguity. |
| G2 | Candidate concepts, rationale and trade-offs | Select one idea. |
| G3 | Demo scope, task plan, commands and time budget | Approve the exact plan version before code writes. |
| G4 | Test evidence, rubric score, rule compliance and open findings | Confirm mandatory requirements are satisfied and explicitly accept any non-blocking residual issues, or request rework. |
| G5 | Complete deliverable checklist, files, links and disclosures | Approve the validated package revision. |
| G6 | Recorded outcomes and proposed lessons | Confirm lessons and their sources, including an explicit no-lesson record if appropriate. |

New scope, writing outside the approved workspace, destructive operations or external actions such as publishing, sending credentials or deploying to a remote environment require a separate explicit decision covering the exact proposed action. Unsupported actions pause for the participant to perform them. Approval never overrides provider permissions or confirmed event rules. Approval requests survive restarts and expire when the reviewed artifact changes. Evidence invalidated by a code or scope change is regenerated before readiness and package approval.

## Competition history and persistent memory

Maintain a local SQLite history alongside versioned run artifacts. Every record carries a run ID, timestamp and relevant revision or artifact reference. A run holds its event identity, current stage, status, deadline, rules, provider assignments, approvals, attempts, validation results, evaluations and submission state.

Retrospectives record official placement or scores when available, actual feedback, successful techniques, failed approaches, supporting evidence and confirmed lessons. Unknown outcomes are explicitly marked pending. A later result import updates history and can invalidate affected retrospective lessons for reconfirmation. Historical lessons are offered as opt-in context with their source competition and applicability constraints. Current event rules take precedence. Native provider credentials remain outside competition records and artifacts.

## Non-functional requirements

| ID | Requirement and MVP measure |
| --- | --- |
| NFR-01 | Usability and performance. Help documents all public commands. Local status and history reads finish within 2 seconds at p95 on a reference development machine with 100 runs, each with 100 events, excluding provider calls. |
| NFR-02 | Reliability. Forced process termination at each required gate restores the same pending decision and artifact hash. Two concurrent executions against the same project cannot both acquire the writer lock. |
| NFR-03 | Interoperability. Both provider adapters pass the same result-contract suite and each completes an opt-in live smoke test using its supported installed CLI configuration. Record supported versions and failure behavior. |
| NFR-04 | Privacy and permissions. Test credentials and token-shaped values never appear in persisted normalized logs, prompts or exported artifacts. Paths outside approved roots are rejected and unauthorized tool writes are blocked by execution constraints. |
| NFR-05 | Bounded execution. Agent timeouts stop the active process group within 10 seconds of the configured limit. Exhausting the attempt budget pauses execution before the next provider call. |
| NFR-06 | Maintainability. Version state and artifact schemas and skill contracts. Reject incompatible versions with actionable errors. Unit and integration tests run with fake providers, without network or credentials. |

## MVP acceptance criteria

Each criterion is a release test. Phase references identify the primary implementation owner in the [implementation plan](IMPLEMENTATION_PLAN.md#development-milestones).

| Test ID | Requirements | Observable pass condition | Phase |
| --- | --- | --- | --- |
| AC-01 | FR-01 | Initialize two fixtures using distinct projects and deadlines. Verify unique IDs, source byte hashes and preserved existing files. Invalid timezone or missing rules fails without creating a partial run. | 1 |
| AC-02 | FR-02, NFR-03 | Fake installed and missing/unauthenticated CLI cases produce accurate doctor status. Each installed provider separately passes a live read-only task with native authentication and no credentials in Hackgent outputs. | 2 |
| AC-03 | FR-03, NFR-03, NFR-05 | Each adapter yields the common result for success, nonzero exit, timeout, malformed output and cancelled process fixtures. Explicit provider switching preserves approved inputs and logs the change. | 2, 4 |
| AC-04 | FR-04 | All eight skills pass schema tests and generate their required artifacts on representative AI and software inputs. Missing or invalid output cannot complete a stage. | 3 |
| AC-05 | FR-05, NFR-02 | Pause at each G1–G6, restart in a new process, and confirm unchanged approval payload. Resume after valid decision without re-invoking completed tasks. A simulated crash during a write requires reconciliation. A concurrent writer is rejected. | 4, 5 |
| AC-06 | FR-06 | Rejection routes to the allowed stage. Stale approvals fail after artifact modification. Build does not start before G3. G5 cannot approve an incomplete package. Every gate event retains actor, time, reason and reviewed hash. | 4, 6 |
| AC-07 | FR-07, NFR-05 | Advance a fake clock beyond the deadline and exhaust a configured attempt budget. Verify that further implementation is paused, the CLI explains the limit and an authorized update permits progress. | 4 |
| AC-08 | FR-08 | Validate a fixture with a passing test, a failing test and an unperformed demo check. Results are accurately classified and reference command evidence. Blocking failures prevent readiness. | 3, 6 |
| AC-09 | FR-09 | Score a weighted three-criterion rubric, including an evidence gap. Verify correct normalized total, criterion coverage and traceability. Test distinct reviewer routing and disclosure of single-provider review. | 6 |
| AC-10 | FR-10 | Generate and verify all required submission files and manifest entries, detect a missing file and stale hash, and block G5 until corrected. Record a manual receipt or explicit no-submission outcome. | 6 |
| AC-11 | FR-11 | Close a run, add confirmed lessons and later import a result. Restart, search, inspect and select one lesson for a new run. Verify provenance and isolation of other run data. | 5 |
| AC-12 | FR-12, NFR-01, NFR-04, NFR-06 | Validate status JSON, local read performance, redacted errors, path escape rejection and schema version errors. All public commands are discoverable via help. | 1–7 |
| AC-13 | All MVP requirements | Complete two end-to-end fixture runs, one AI and one software, covering all eight stages, G1–G6, a review-driven rework and manual submission recording. Also complete a no-submission retrospective. | 7 |

## Future feature priorities

| Priority | Feature | Prerequisite |
| --- | --- | --- |
| P1 | MCP-backed event, repository, documentation and issue-tracking tools with per-tool permissions and provenance. | Stable skills, action approval policy and end-to-end validation. |
| P1 | Richer judging simulations with multiple reviewer perspectives and calibrated feedback using actual outcomes. | Persistent evaluation history and evidence schemas. |
| P2 | Approved deployment, demo capture and organizer-specific submission integrations. | Explicit consent, connector-specific rules and reliable external action reconciliation. |
| P2 | Team collaboration, shared memory and parallel isolated implementation workspaces. | Multi-user authorization and concurrency design. |
| P3 | Dashboard, advanced semantic history retrieval and cross-event analytics. | Validated local CLI workflow and enough confirmed historical data. |
