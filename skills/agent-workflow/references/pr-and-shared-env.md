# Stacked PRs, AFK Mode & Shared-Environment Guardrails

Consult when coordinating dependent PRs, advancing branches while the maintainer is away, bundling related issues, or running multiple agents in parallel on one machine.

## 1. Stacked PRs

Use a stack when change B depends on unmerged change A and cannot cleanly branch from the default branch.

- **Naming & shape**: bottom PR targets `<default>`; each upper PR targets the branch below it and ends its title with `(stack from #N)`. Keep each PR scoped to its own concern.
- **Merge & restack order (bottom-up)** after a base PR is squash-merged:
  1. **Retarget the next PR to `<default>` first**—never delete a remote base branch while an open PR still targets it (GitHub auto-closes dependent PRs).
  2. Restack with `git rebase --onto origin/<default> <old-base-tip> <branch>` and push with `--force-with-lease`.
  3. Remove `(stack from #N)` from the title, update body/short head, and notify upper stack owners.
  4. Wait for required CI on the retargeted head before asking for merge approval (feature-branch CI may skip default-branch checks).
- **Skip redundant work**: a restack/merge whose resulting tree is identical to the previous validated tree needs no rebuild or re-review; manual or semantic conflicts require rebuilding affected areas.

## 2. AFK mode (maintainer away)

Work continues on branches while the default branch stays untouched.

- **Hard rules**:
  - Never merge PRs, push to `<default>`, publish releases, delete remote branches, or run irreversible operations.
  - Never treat a standing plan or "merge when done" wish as approval; approval binds only to a specific reviewed head SHA.
  - Separate CI **code failures** (return to owning agent) from **infrastructure flakes** (rerun).
  - Record product/security/irreversible questions next to the queue entry instead of guessing.
- **Ready-to-merge queue** (group by repo, ordered by recommended merge sequence):
  ```text
  repo | #PR | short head | closes #... | risk | review result | CI | blocked by / decision
  ```
- **On return**: present the queue in merge order with one-line summary, review/CI status, risk/breaking changes, and recommendation; wait for explicit approval per PR head.

## 3. Fast-fix bundling

Related small issues touching the same module or verification path may land in one PR without a rigid line cap, provided:
- PR body lists `Closes #...` and includes one short section per issue (change, acceptance verification, behaviour/API break, and impl vs. test line counts).
- Every issue's acceptance bar and review stop-loss threshold remain intact.
- Any review fix that introduces a **new mechanism** moves into a stacked follow-up PR instead of inflating the current PR.

## 4. Multi-agent shared-environment guardrails

- **Git isolation**:
  - Never run `git gc`, `repack`, `prune`, or `maintenance` inside a shared worktree repository (object stores are shared).
  - Never discard uncommitted work with bare `git reset --hard`, `git checkout --`, or untagged `stash`; commit WIP early and push early.
  - Use `git -C <absolute-path>` in multi-step commands instead of relying on `cd` (a failed `cd` silently mutates the wrong checkout).
  - One owner per branch and worktree; never check out commits inside another agent's worktree.
- **Containers, caches & disk**:
  - Tag/label disposable test containers by worktree or task ownership; remove **only** resources matching your exact ownership label via `docker rm -f -v` (never match by name prefix, uptime heuristics, or prune named volumes).
  - Use isolated build/cache directories per worktree and check free disk space before heavy builds.
- **Reliable shell & exit codes**:
  - Capture a command's exit code on the very next line (`cmd; rc=$?`) and report `rc`—never judge a command through `| tail` or `| grep` (the pipe masks non-zero exit codes).
  - Report exact commands/test sets actually executed and anything skipped; never claim "all tests pass" when subsets were skipped.
  - In `zsh`, unquoted `$vars` do not word-split; quote explicitly or run split loops in `bash -c` / PowerShell arrays.
