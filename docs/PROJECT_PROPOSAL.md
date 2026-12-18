# Hackgent Project Proposal

## Executive summary

Hackgent is a local-first, CLI-driven assistant for teams competing in AI and software hackathons. It takes a competition brief through rule analysis, idea selection, planning, development, testing, judging rehearsal, submission preparation and retrospective. A Python orchestration layer coordinates Codex and Claude Code as complementary execution agents, with reusable hackathon skills, explicit human decisions and durable competition memory.

The vision is to help participants deliver a working, well-evidenced project that addresses the actual judging criteria within the competition deadline. Over successive events, Hackgent should compound the team's learning by recording which decisions, techniques and evidence contributed to outcomes.

The [product requirements](PRD.md) define the MVP behavior and acceptance criteria. The [implementation plan](IMPLEMENTATION_PLAN.md) defines the architecture, sequencing and verification strategy.

## Problems and opportunity

| Participant problem | Consequence | Hackgent response |
| --- | --- | --- |
| Long, ambiguous rules and judging rubrics | Teams miss eligibility, required deliverables or scoring opportunities. | Convert the brief into a cited requirements and rubric checklist, then seek human confirmation. |
| Time pressure and scope creep | A promising idea turns into an unfinished prototype. | Rank ideas against the rubric, select a minimum demoable scope and track time remaining. |
| Fragmented coding-agent conversations | Context disappears between sessions, providers and competition stages. | Persist approved decisions, artifact references, task progress and run results in a shared workspace. |
| Reliance on a single agent's assessment | Weak assumptions and defects survive until judging. | Use a distinct reviewer when available, with a structured rubric and evidence-backed findings. |
| Last-minute submission work | Teams omit setup instructions, demo materials or required disclosures. | Generate and validate a local submission package against the confirmed rules. |
| Lessons lost after an event | Teams repeatedly make the same planning and execution mistakes. | Record actual outcomes, feedback and reusable lessons with provenance. |

## Product vision and target users

- Solo hackers who need a planning partner, coding assistant and independent critic while retaining responsibility for decisions.
- Small teams with a technical lead coordinating implementation and a product or presentation lead preparing the final pitch.
- Repeat competitors who want searchable histories of previous submissions, judging feedback and effective approaches.

Typical scenarios include a 24-hour AI application hackathon with a required model integration, a weekend software competition with a working demo and public repository requirement, and preparation for a new event using lessons from a previous entry. The MVP runs on one participant's workstation and can support collaborators through ordinary repository and artifact sharing.

## Proposed hybrid agent architecture

Python owns competition state, policy checks, skill selection and workflow control. LangGraph manages the sequence, conditional rework and resumable approval checkpoints. Codex and Claude Code supply coding, reasoning and review capabilities through their installed command-line interfaces. A provider-neutral skill library supplies stage-specific instructions and structured deliverable contracts.

The default pairing is Codex for implementation and Claude Code for review. The operator may configure either provider for either role. A single-provider run is supported when needed, and the evaluation report records whether its reviewer was independent.

```mermaid
flowchart TD
    H[Participant] --> CLI[Hackgent CLI]
    CLI --> G[Python and LangGraph orchestrator]
    G --> S[Portable hackathon skills]
    G --> A[Human approval checkpoints]
    A --> CLI
    G --> P[Provider adapters]
    P --> C[Codex CLI]
    P --> CC[Claude Code CLI]
    C --> W[Competition workspace]
    CC --> W
    G --> M[(Local checkpoints and competition history)]
    G --> W
    M --> G
```

The installed provider CLIs use their own locally configured authentication. Hackgent should reuse an operator's existing supported login, with no Hackgent account or additional mandatory model API key for a supported local configuration. The provider handles credential storage and renewal. Each user's access, usage limits and permitted authentication methods remain subject to the provider's configuration. See [Codex authentication](https://learn.chatgpt.com/docs/auth) and [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference).

## Competitive advantages

| Capability | Intended advantage |
| --- | --- |
| Competition-specific workflow | Rubric, deadline and deliverable requirements inform every stage, from idea choice to demo preparation. |
| Complementary execution and evaluation | Cross-provider review surfaces implementation and presentation weaknesses early enough to address them. |
| Portable skills | Shared skill definitions make workflows repeatable across agents and events. |
| Human-directed autonomy | Explicit review gates protect pivotal decisions while agents execute bounded tasks between them. |
| Persistent evidence and history | Participants can trace a claimed feature to tests or demo evidence and reuse verified lessons. |
| Local-first CLI | Participants work in their existing development environment with their configured coding agents. |

## Expected outcomes and success metrics

These are proposed release targets and pilot measures. The [MVP criteria in the PRD](PRD.md#mvp-acceptance-criteria) govern delivery.

| Measure | Target | Measurement |
| --- | --- | --- |
| End-to-end completion | Complete all eight stages in two controlled sample competitions, including one AI and one software project. | Terminal run record, artifact manifest and retrospective for each fixture. |
| Rule coverage | 100% of confirmed mandatory rules have an evidence reference or an explicit unresolved status. All mandatory rules must pass before final package approval. | Checklist audit against the approved brief. |
| Recoverability | Resume every required approval checkpoint after process restart without repeating completed provider calls. | Integration test events and artifact hashes. |
| Review coverage | Every rubric criterion has a score, rationale and evidence or an identified evidence gap. | Review report validation. |
| Participant efficiency | In a pilot of at least three teams or solo participants, target a 25% median reduction in reported time spent on planning, coordination and submission preparation versus their own prior comparable event. | Time log and baseline questionnaire, with limitations recorded. |
| Reusable learning | Every completed run has an outcome record and at least one user-confirmed lesson or an explicit record of no lesson. | History query and retrospective artifacts. |

Official judging placement, participant satisfaction and quality of past lessons should be tracked in pilots. Winning a competition depends on judging, execution and the other entries.

## Technical feasibility and risks

The design can use mature local components. Codex offers a non-interactive command and machine-readable results. Claude Code exposes a programmatic print mode and structured output. LangGraph supports persistent workflow state and interruption for review. Python can integrate the CLIs through subprocess adapters and maintain durable local records with SQLite. See [Codex automation](https://learn.chatgpt.com/docs/non-interactive-mode), [Claude Code programmatic usage](https://code.claude.com/docs/en/headless) and [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts).

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Provider authentication, limits or CLI changes | Agent work stops during a deadline. | Preflight availability and versions, isolate adapter contracts, pause on authentication failure and allow an explicit provider switch. |
| Inaccurate rule interpretation or inflated evaluation | Ineligible submission or poor allocation of effort. | Cite rule excerpts, require approval of the interpreted brief and validate scores against evidence. |
| Unsafe tool actions or hostile content in a competition brief | Workspace damage or disclosure. | Treat source material as data, constrain agent permissions, scope writable files and require approval before sensitive external actions. |
| Agent conflicts and repeated side effects | Lost changes or duplicated work. | Serialize repository writers, track task attempts and reconcile interrupted edits before retrying. |
| Time or usage overruns | Incomplete project or unexpected costs. | Enforce time and attempt budgets, surface remaining capacity and prioritize demo-critical work. |
| Misleading history | New events inherit outdated assumptions. | Store source, event context and verification status for lessons, and confirm applicability against new rules. |

The MVP favors a complete local workflow with manually performed external submission. Integrations for event sites, communications, team-wide services and MCP tools follow the validated core workflow.
