# PR Gate Checklist (Over-Design, Thresholds & Security Scope)

Consult during the **Standards** axis and **Aggregate** step of `code-review` to catch agent over-design, prevent patch loops, and bound security findings.

## 1. Over-design is a finding

For any diff that adds public APIs, types, abstractions, config knobs, or review fixes, check these six questions. Report each confirmed failure as **Minor** (or **Major** if it introduces correctness/maintenance risk) and name the simpler alternative:

1. **Can this be half the size?** If a simpler, direct implementation satisfies the spec, name it.
2. **Does every new public item have a real call site?** Every new public type, trait/interface, generic, hook, option, error family, schema column, background loop, or guard rule must serve a real caller in this change or its target consumer.
3. **Does it reuse what exists?** Check the repo for an existing type, helper, or contract before accepting a new one.
4. **No dual tracks or twin entry points.** Flag duplicate constructors/helpers for the same semantics (`foo` / `foo_with_x`), redundant option matrices, or hand-rolled logic where a shared helper already exists (cite existing `file:line`).
5. **Did a review fix silently grow a new mechanism?** A fix that adds a new public API, background loop, schema column, or cross-module mechanism belongs in a follow-up PR or needs explicit sign-off—report it even if the code works.
6. **Third-round circuit breaker.** If the same mechanism is on its 3rd+ review/patch round, stop patching: recommend either a structural redesign or a narrower documented scope.

## 2. Severity, root-cause deduplication & stop-loss thresholds

Classify findings strictly (never pad; every finding cites `path:line`, what fails, a concrete failure scenario, and a minimal fix):

- **Major**: likely bug, security vulnerability, data loss/corruption, broken contract, or broken docs/templates/tests on public API changes.
- **Minor**: real but bounded defect (edge case, weak test, misleading doc, dual-track API wart, confirmed over-design).
- **Nit**: style only (reported separately; excluded from thresholds).

In the **Aggregate** summary, report **both** raw counts and **distinct root-cause counts** (multiple locations sharing one root cause with a small fix count as 1; docs-only findings do not count toward thresholds):

- **Stop-loss trigger**: flag `STOP_FOR_DECISION` when a single review round exceeds **Major > 3** for the PR, or **Minor > 5 × number of closed issues** (treat a PR closing 0 issues as 1). Recommend stepping back rather than piling on patches.

## 3. Security & auth threat-model boundary

When reviewing auth or security-sensitive changes and the repo documents a threat model (e.g., defended / accepted / out-of-scope rows):

- Only report findings in scope of **defended** threats.
- Treat **accepted** or **not-defended** rows as out of scope unless the diff breaks that row's underlying premise.
- Report newly discovered channels missing from the threat model as a separate **"new channel"** note for the maintainer, rather than silently blocking the PR by default.
