---
name: agent-workflow
description: General multi-agent engineering workflow. Use when structuring outcome-verified tasks, selecting precise engineering/architecture constraints, gating long/autonomous /goal runs, steering mid-flight, running same-thread production self-audits, comparing approaches in parallel worktrees, coordinating stacked PRs / AFK merge queues / shared-environment guardrails, or auditing bloated AGENTS.md rules.
---

General operational patterns for coding agents and multi-agent engineering workflows. Write outcomes and checks, not step lists.

## 1. Effort & execution mode routing

- **Default (`medium`)**: multi-file fixes, bugs, refactors, merges, design iteration, and research.
- **High (`high`)**: deep architecture planning, complex cross-module remediation, or final sign-off reviews.
- **Lighter lane**: single-file edits and routine chores when available.
- **Autonomous / Persistent (`/goal`)**: ONLY when done is machine-verifiable (tests, build, perf target, visual capture check) or bounded by an explicit time budget. Never enable autonomous loops for open-ended tasks with no finish line.
- Model and provider selection stays in user or project config rather than hardcoded here.

## 2. Outcome + Verify brief

Structure non-trivial tasks or worker specs with five fields:

```text
GOAL:     [verifiable end state]
CONTEXT:  [repro, logs, reference commit/files]
OUTPUT:   [deliverables: fix + regression test + brief note]
BOUNDARY: [what must stay untouched]
VERIFY:   [repro -> fix -> re-run repro -> targeted test suite; report commands & results]
```

- Describe intent and look/feel; leave tool choices free unless a hard constraint applies.
- State concrete engineering constraints instead of vague quality requests ("make it clean/safe"). When a task spans architecture, API, DB, concurrency, frontend, reliability, security, testing, observability, or delivery, consult [`references/architecture-terms.md`](references/architecture-terms.md) and pick only the 2–5 terms that directly apply.
- Default implementation guardrails: minimal diff (no drive-by refactors), single source of truth, types/contracts first, pure logic separated from IO, explicit errors (never swallow exceptions), mechanical guards before prose (`compiler > lint > CI > docs`).
- When diagnosing an unclear issue, state uncertainty explicitly ("help diagnose root cause") instead of prescribing a premature patch.
- Blocker/bug fix stall guard: record the full failing set each round and track the best score; when a round repeats the same failing set without a new best, pause surface fixes and inspect shared dependencies first.

## 3. Autonomous `/goal` & render QA loop

```text
/goal [one-sentence outcome]
Constraints:  [hard boundaries, tech/perf limits]
Verification: [automated command / metric / visual check that must pass]
Deadline:     [time budget; if hit, ship best working state + gap list]
```

- For UI / 3D / video artifacts: capture real output (Playwright desktop + 390px mobile screenshots, or full rendered clip with audio), inspect directly, fix overlaps/jitter/desync, and re-verify until a clean pass.

## 4. Mid-flight steer (no restart)

When requirements change during a long run, steer in the same thread instead of restarting:

```text
Steer, don't restart: keep the original goal and finished work.
New constraint: [delta]
Re-check only affected parts, then continue. Deadline: [unchanged / new].
```

## 5. Same-thread production self-audit

Before final handoff on substantial builds, audit in the **same thread** (retaining full context):

1. Rank top 10 issues by impact as the production owner: bugs, missing states, security, performance, and unmentioned product gaps (cross-check relevant domain categories in [`references/architecture-terms.md`](references/architecture-terms.md) when auditing backend, DB, concurrency, security, or reliability paths).
2. Attach concrete evidence to every item (`file:line`, failing command, or screenshot).
3. Fix the top 3, prove each fix with verification output, and report the remaining items.

## 6. Parallel worktree A/B comparison

When torn between two designs:
- Dispatch two isolated worktrees (never share mutable files) with identical data and acceptance criteria.
- Capture side-by-side screenshots/metrics, score every criterion, recommend one, and leave both unmerged for approval.

## 7. Stacked PRs, AFK queues & shared-environment guardrails

When managing dependent PRs, continuing work while the maintainer is away, bundling related fixes, or running multiple agents on one machine, consult [`references/pr-and-shared-env.md`](references/pr-and-shared-env.md) for:
- Stacked PR retarget-before-delete & `rebase --onto` protocol;
- AFK mode hard lines and the `Ready-to-merge` queue format;
- Fast-fix bundling rules (bundle without relaxing acceptance or review thresholds);
- Multi-agent Git, container, worktree, and exit-code safety guardrails.

## 8. Repo `AGENTS.md` / `.agents/` audit

When onboarding or auditing a repo's agent instructions, run a read-only audit before editing:
- Flag broad formatting, generic style, or frontend taste lectures to test-remove one by one.
- Flag obsolete or deprecated model/reasoning-mode/service-tier configs.
- Flag stop-and-ask rules on tasks already protected by automated tests, and tasks lacking verification.
- Separate security/permission guardrails and leave them untouched. Present the minimal diff plan first.
