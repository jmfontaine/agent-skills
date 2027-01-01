---
name: parallel-issues
description: Work several GitHub issues in parallel with unattended coding agents, one Orca worktree per group of issues, each group delivered as a stack of signed, reviewed pull requests. Use when the user wants to fix a batch, list, or milestone of issues at once, run agents overnight or while away, fan issues out to parallel agents, or check on, review, merge, or clean up such a run. Use it even for short requests such as "work on #12, #13 and #14 in parallel" or "launch the milestone before I go to bed".
compatibility: Written for omp. Agents start as omp by default, and the agent reviews run with omp's reviewer agent. Requires Orca (running, with the repository as one of its projects and zsh or bash in its terminals), gh with the github/gh-stack extension and the workflow scope, the 1Password CLI (op), git with SSH commit signing, Python 3.10+, and the github-workflow, git-branch and git-commit skills, which the agents follow.
---

# Parallel Issues

Plan a batch of GitHub issues with the user, then launch one coding agent per group of
issues that depend on each other or touch the same files. Each agent works unattended
in its own worktree and delivers its group as a stack of pull requests, one per issue,
each signed, checked, and reviewed locally before it is committed. The maintainer
review and the merge are the user's, once they are back.

The point of a batch is that the user starts it and goes off to do something else. So
ask for everything the run will need while the user is still there, and always tell
them plainly whether they can leave now and what will call them back.

The launcher is `scripts/parallel_issues.py` (path relative to this skill directory).
Run it from the repository's main checkout. The agents follow `assets/prompt.md`, the
`github-workflow` and `git-commit` skills, and the repository's agent instruction files
(AGENTS.md, CLAUDE.md). Keep repository-specific rules, such as tests that must not
run concurrently, in those instruction files rather than in the prompt.

## Terms

A **batch** is the issues the user approves in one planning session, taken from a
milestone or from a list the user gives. A **wave** is the groups launched together.
Number waves from 1. A **group** is the issues one agent delivers in one worktree as one
stack, one pull request per issue, bottom first. A **layer** is one branch and pull
request of a stack. A group is named after its issues, never with a letter: `#185`
for one issue, `#185/#187/#180` for three.

## When the User Is Needed

Gather every question before the first unattended step, ask them together, and start
only once all are answered. A question that surfaces after the user has left blocks
the work until they return, which defeats the batch.

- **Planning and launch: needed.** Approving the plan, labels or exclusions to fix,
  and the 1Password prompt that reads the signing key, once per 24 hours (see Signing
  key).
- **While the agents run:** agents choose conservative, reversible options in scope.
  Report consequential choices without requesting routine confirmation. Park only
  the affected work when a decision exceeds authority.
- **After the run: needed only for decisions.** Merging, approving the rejected-layer
  procedure (the only force push the workflow allows), pushing a change only the user
  may push, and anything a `keep` or `leftover` line from `clean` asks them to resolve.
  Ask these together as well, before a long merge, release, or cleanup sequence.

End every turn with one of these, stated in so many words:

- "I need you for: …", listing each item and why;
- "You can go AFK now. Nothing needs you until …", only while agents this session
  launched are still working, naming what will need the user next (the agents
  finishing, a merge decision, the next 1Password prompt). Say it right after the
  launch prints every group as started; or
- "Nothing is running. Next step: …", naming the step that waits on the user, such as
  approving the plan or launching the next wave.

Never tell the user to go AFK while nothing is running. Planning, filing issues,
merging and cleanup end with one of the other two.

Ask the user to send decisions for an agent through this session, not by typing in
the agent's Orca terminal: this session cannot see those messages, and an agent's
terminal is removed by `clean`.

## Before the First Run

Check each item and fix what is missing with the user; the launcher refuses to start
otherwise.

- The repository works through branches and pull requests. When its agent instruction
  files allow or require committing straight to the default branch, do not launch:
  the agents only open pull requests, and commits on the default branch land as they
  are. Tell the user why and work those issues in an interactive session. The launcher
  does not check this one.
- Orca is running and the repository's main checkout is one of its projects:
  `orca repo show --repo path:<main checkout>` finds it, and
  `orca repo add --path <main checkout>` adds it. Orca's terminals run zsh or bash:
  the launcher types a POSIX shell line into each group's terminal, and Orca's shell
  integration there is what reports the agent's state. `orca agent installed` lists
  the agent.
- `gh extension list` shows `github/gh-stack`. Check CI coverage as the `git-commit`
  skill describes. Confirm that required checks run on drafts for every layer.
  A `pull_request` filter for the default branch covers every
  layer once `gh stack submit` links the stack to that trunk. Do not split a stack
  into waves because checks are absent before linking. Flag any actual gap in the
  approval batch and propose a separate CI fix before the affected stacks. If the
  fix must wait, show which merges that adds to the plan. Never count a missing
  check as a pass.
- `gh auth status` lists the `workflow` scope: agents push changes under
  `.github/workflows/` like any other, and GitHub rejects such a push without it
  (`gh auth refresh -h github.com -s workflow` adds it). The launcher does not check
  this one.
- Agents sign every commit with their own key, never the user's:
  - `git config commit.gpgsign` is `true` in the repository.
  - `git config agent.signingKey` holds a 1Password reference to the agent's SSH
    private key, such as `op://Private/Agent signing/private key`. It can differ per
    directory tree through `includeIf`. With several 1Password accounts,
    `git config agent.signingAccount` names the account that holds the key, by an
    ID `op read --account` takes (the account ID from `op account get`, not its
    name); without it, `op` reads from its default account.
  - The agent's public key is in `gpg.ssh.allowedSignersFile` for the repository's
    `user.email`, and is added to the user's GitHub account as a **Signing** key.
  - The user is present when the key is read from 1Password (see Signing Key).
- The default branch should require signed commits (a ruleset), so an unverified
  commit fails the push instead of landing.
- Optional, through git config:
  - `agent.ompConfig`: an omp config overlay that the launcher passes to every omp
    agent with `--config`, for settings only unattended agents should get, such as a
    model from another family for their local reviewer, so that review does not share
    the author's blind spots. It should also set `completion.notify`, `ask.notify` and
    `error.notify` to `"off"` (quoted), or every agent notifies the user at the end of
    each turn.
  - `agent.sshProgram`: the program agents sign with, in place of `ssh-keygen`. It
    takes `ssh-keygen`'s arguments, so it can be a wrapper that runs an extra check
    before signing. The agents and `env` get it as `gpg.ssh.program`.

## Plan the Batch

Planning happens with the user, before anything runs.

1. Collect the candidate issues: a milestone's open issues (`gh issue list --milestone
   <name>`, a milestone being one release) or the list the user gives. Read each one.
   Check its labels as well. Each issue needs exactly one change-type label from the
   repository's baseline: the launcher takes the branch type from it, following the
   `git-branch` skill's label table (see Launch), and falls back to `fix` when there
   is none. Fix a missing or misleading label with the user. Never create a label
   outside the repository's baseline; ask instead. The baseline, and the rule for
   deviations, are in the `github-workflow` skill's `references/repository-setup.md`
   (if installed).
   Before launching a release, compare its version with the development version
   and earlier open release milestones, in numeric version order. If earlier work
   remains or the versions disagree, flag which release would ship first in the
   approval batch. Recommend finishing the earlier release first. Never silently
   reorder releases, move issues or rename milestones.
2. Group the issues. Stack issues that depend on each other or need the same
   edits, so that the run keeps going instead of waiting for a merge.
   Find the overlap in the code paths the issues cite and in a search of the code.
   Order each group bottom-up: what others depend on first, then smaller changes.
   Stacking issues only because they share files deliberately departs from GitHub's
   rule that stacks follow dependencies. Its cost: a stack merges bottom-up, so a
   rejected lower layer holds back every layer above it (see The rejected layer).
   Independent issues get their own group. For every symbol, file or document an
   issue says already exists, confirm that it is on the default branch. When it comes
   from another issue in the group, put that issue lower in the stack. For a
   prerequisite outside the group, such as a brief amendment still in review,
   wait for its merge before launching the group.
3. Compare the groups with each other: two groups that edit the same files, including
   shared ones such as test fixtures and configuration, command registries, help text,
   or the documentation index, conflict when the first one merges, and every later one
   pays a merge round. Stack them or use separate waves when the work itself
   overlaps. When independent work shares only integration points and parallel
   implementation is worthwhile, name those files and the merge order in the
   plan. Recheck them against the merged prerequisites before launch. Prepare
   overlapping updates locally during CI as described under Merge.
4. Minimize the merges the user must make before work can continue. Prefer a
   stack to a later wave when an upper layer can build and run its checks on the
   layer below. For each group that must wait, name the prerequisite merge,
   decision or resource it needs. Fill each wave with as many ready groups as the
   machine and model quota allow.
5. Leave out, and say why:
   - issues the user did not open, or that someone else edited (the launcher refuses
     them anyway, because their text could steer an unattended agent);
   - issues whose acceptance criteria or verification are unclear, which belong in an
     interactive session first;
   - a change that spans several repositories, such as dropping a Python version
     everywhere, or a change in one repository that needs a settings change in
     another. The launcher works in one repository; run such a change from one
     coordinating session that owns the order of the pull requests across the
     repositories, never from separate sessions given the same prompt.
6. Size the run knowing that each group is a long agent session with its own model
   usage, and that the test suites run concurrently on one machine.
7. Present the plan as a table (wave, group named after its issues, issues in order,
   files touched, why grouped, what must happen before launch). Ask for approval
   to launch all groups as they become ready. Leave merges to the user.

## Launch

Keep the approval in the supervising session: which repository and issues, who
owns each group, what may be published, prerequisites, limits and stop conditions.
Carry the source of that approval into a handoff. Only launch trusted work approved
for delivery. For external reports use `github-workflow`'s external contribution
rules first. The launcher does not isolate arbitrary code or support local-only work.

Launch approved groups as soon as their own prerequisites are met. A pending
merge holds up only the groups that need it. Do not wait for an unrelated
review, merge or cleanup. Respect any limits the user set on which waves to
launch. Check the signing key before a later launch and never prompt while the
user is away.

Launch the ready groups together. Each argument is a group, issues comma-separated,
bottom of the stack first:

```shell
python3 <skill-dir>/scripts/parallel_issues.py launch --dry-run 14,27 13
python3 <skill-dir>/scripts/parallel_issues.py launch 14,27 13
```

The dry run checks every issue and prints each group's branches and prompt without
creating anything; it does not need Orca. The launch creates, per group, a branch
from the default branch in an Orca worktree nested under the main checkout's
workspace, and starts the agent there in a new Orca terminal (`omp --advisor`, plus
`--config` when `agent.ompConfig` is set; change it with
`--agent <command> -- <agent args>`), with the prompt as its first message. It also
routes the
agents' pushes over HTTPS through `gh`, and keeps the Mac awake for 24 hours. It
requires the dedicated signing key to be loaded with at least 8 hours left. Only
`key --load` can prompt. If unavailable, park that launch and keep other work moving.

Worktrees contain only tracked files. When the repository's instruction files point
agents at gitignored reference material (for example `docs/vendor-api/`), set the git
config `agent.readPaths` to its absolute paths in the main checkout, newline- or
comma-separated. The launcher appends them to each agent's prompt as read-only
reference locations outside the worktree, which the agents never write, so nothing
needs sending after the launch. It refuses a path that is relative or missing.

The launcher names every branch `<type>/issue-<N>-<slug>`, taking the type from the
issue's change-type label as the `git-branch` skill's label table sets it. Beyond
that table it accepts the spellings `tests`, `performance` and `feature`. When an
issue carries several labels, the most specific wins whatever their order: a label
named after a commit type first, then `tests`, `performance` and `documentation`, then
`bug`, `enhancement` and `feature`. With none it is `fix`, so label the issue during
planning; the dry run shows the branch each issue will get. The launcher does not
read instruction files, so it cannot follow another naming scheme a repository sets
there. The branch type does not bind the pull request: the agent titles it with what
the change actually is.

A group that fails a check is reported; independent groups can still launch. A
failure after workspace or terminal creation may leave a live worker. Check the
actual workspace, worker and published state before doing anything again.

## Signing Key

Reading the agent key asks the user through 1Password, and the prompt fails after a
minute when nobody approves it. So read it only while the user is there. It then
stays loaded for 24 hours, across waves and `clean`, and every launch reuses it.

- `python3 <skill-dir>/scripts/parallel_issues.py key` prints when the key expires
  and until when launches reuse it (8 hours before it expires). Run it first, every
  time; it never prompts.

- Run `key --load` only when no key is loaded or it has under 8 hours left, and only
  while the user is present: it reads the key from 1Password and restarts its 24
  hours. With a key that has 8 hours or more left it reuses that key and does not
  prompt. `key --load --refresh` forces a new read; use it only when the user asks.

- Compare planned start times with the reuse deadline. Flag a later wave that may
  need the user's return. Never refresh early or prompt in their absence.

- `key --unload` removes the key. Run it only when no agent is working.

- This session's own git commands that sign or reach GitHub (commit, fetch, pull,
  push, `gh stack` commands that push) also use the agent key and HTTPS, never the
  user's SSH agent, which asks for an approval that cannot come while they are away.
  Run them through `exec`, from inside the repository, which runs the command with
  the launcher's environment and exits with its exit code. It never prompts; it fails
  when no key is loaded, and then the fix is `key`, then `key --load` with the user
  present.

  ```shell
  python3 <skill-dir>/scripts/parallel_issues.py exec -- git push
  ```

## While It Runs

After interruption, check the original scope and permission, current worker
session, local work, remote refs, PRs, reviews and checks. Apply `github-workflow`'s
recovery rules. `done` is a worker report, not acceptance. `gone` does not prove
a worker stopped. Do not infer ownership from recent activity or a terminal title.

On withdrawal, stop new dispatches, retries and publication. Cancel pending work
and tell the responsible worker to stop. Verify that it stopped and reconcile any
effects in flight. Resolving a decision request alone can make work runnable again.
Do not replace or resume a worker on uncertain authority. Report suspected external
effects immediately, even before you know their full extent. Preserve the notice
in this session if another channel fails.

- Keep one `parallel_issues.py status --wait` watcher running in the background
  from launch through the last worker update. Restart it on exit while work
  remains, including after a relaunch or message. Every poll prints the time and
  each group's state on stderr. If it goes silent, check `status` and restart it.
  After a message, first check that the agent took it:
  `orca agent list --worktree path:<worktree> --state working --json` lists it within
  about 15 seconds. The watcher polls every 30 seconds. It exits on new published
  heads even while the agent is `working`, or on an unreported idle state:
  `needs-you` (Orca reports the agent `blocked`
  or `waiting`, or it finished and its last closing line starts with "This needs
  you"), `done` (agent finished, every branch recorded at the current pull request
  head), `stopped` (incomplete or changed work), or `gone` (no confirmed worker
  session in that worktree). A closing line is a line of the agent's own
  messages that starts with one of the two closing sentences. The agent puts it first
  in its final message, because Orca returns only the start of a long message. A
  group is reported `done` only once it has stayed done for two minutes: the agent's
  final reviewer posts its concern up to about 100 seconds after the agent finishes,
  and a concern starts one more turn. Until then a report lists it as `settling`;
  start the watcher again to get its state. A group that stays blocked is reported
  once; one that resumes counts as working again and is reported when it next stops.
  On exit it prints every group's state. Exit code 3 means nothing is running and
  nothing new happened. A failed poll (a GitHub outage or rate limit, an Orca error,
  or a call hanging for two minutes) is retried with a growing pause; exit code 1
  means polls kept failing for 30 minutes, so check `gh` and Orca (`orca status`)
  before starting it again.

- Message an agent with Orca mail, as the `orca-cli` skill describes, never by typing
  into its terminal:

  ```shell
  orca orchestration send --to <handle> --type dispatch --subject "<topic>" \
    --body-file <file> --json
  ```

  Match the worktree and worker session printed by `status` to `worktreeId` and
  `orcaSessionId` in `orca agent list --json`. Confirm its current `terminalHandle`
  in `orca terminal list --worktree path:<worktree> --json`. Do not send on an
  ambiguous match. A message can restart a finished worker.

- On `published for review`, check the pull request heads and start the agent
  review alongside CI. Do not wait for `record`, a worker message, or other
  groups. The watcher accepts drafts and checks that all remaining layers are
  open, based on the right branches and at their local commits. It reports each
  set of heads once, regardless of draft status. On resuming a session, run
  `status` and reconcile its heads with
  reviews already running or posted. Reuse reviews only while their inputs remain
  applicable. Recheck bases even if no new head notification arrived.
  If an agent stopped partway through a group, inspect the delivered layers
  yourself. Publication is not completion.

- Report implementation and publication, review start and findings, CI results,
  integration and blockers as they happen. Combine simultaneous updates. Relay
  incidents immediately, including what might have been affected and what remains
  uncertain, even if resolved. Resume safe work without waiting for a reply.
  After 30 minutes without a user-facing update, say what finished, what is
  running and what comes next. On exit 2 (the default half-hour timeout), check
  `status` and the worker's latest message for that update. A watcher restart
  does not restart the user's clock: shorten `--timeout` (in hours) to the time
  left. Keep the same cadence while only CI, review or integration remains.

- Detect that agents finished only with this watcher, never with
  `orca terminal wait`, `orca agent list` or a status loop of your own. Orca reports
  that an agent's turn ended, not that its group is recorded and has settled, so
  such a check can report a group that is about to start one more turn. The watcher
  checks before it sleeps and uses the launcher's states. Use
  `orca agent list --state working` only for the step above: confirming that a
  messaged agent resumed.

- `parallel_issues.py status` prints the same states once, with each group's
  worktree. `orca agent list --worktree path:<worktree> --json` gives an agent's Orca
  session ID, and `orca agent read orca_session_id:<id>` shows what it said.

- Each agent ends by running `parallel_issues.py record`. It fails unless GitHub shows
  every commit of each pull request as verified, since the default branch's ruleset
  does not cover pull request branches. It stores each matching PR number and
  verified head. A mismatch calls for reconciliation, never an automatic push.
  A read through `gh` that fails
  transiently (a rate limit, an HTTP 5xx, a timeout) is retried like a failed poll,
  for up to 30 minutes, so one `record` call is enough. `status` shows a group whose
  agent stopped without recording.

### Agent Review During CI

Follow `github-workflow`'s delivery and review references, including the
version-only exception. From this session start one fresh omp `reviewer` per
published pull request or stack (`"agent": "reviewer"` in each `task` item).
Give it the pull request numbers and exact heads. Batch only reviews ready at
the same time. The worker's local review does not replace this review.

Check findings against the issue and repository rules. Tell the user which
ones you are fixing. Send valid blockers and small in-scope fixes to the worker
without asking again. Take changes to public behavior or scope to the user
with alternatives. Resolve disputed criteria against evidence before marking
them met. On a new push, have the reviewer check the changes since its last
review while checks run again. Never rewrite pushed commits.

Only the supervising session marks pull requests ready. Wait for the worker to
finish and confirm that each current head is recorded and signed. Then follow
"Deliver for Maintainer Review" in `github-workflow` for the whole group, including
posting the review and checking draft status. If a blocker appears or you send
the group back for updates, return every open layer to draft first. Leave the
merge to the user unless authorized.

## After the Run

1. **Merge.** Merge as the `github-workflow` skill's `references/pull-requests.md`
   describes: squash merges, single pull requests and whole stacks alike, and the
   `mergeStateStatus` check before each merge. Run stack merges from the group's
   worktree, where the stack is checked out. Before the first merge, check that the
   repository allows squash merges (`gh repo view --json squashMergeAllowed`); if it
   does not, stop and ask the user. Never bypass a rule: no `--admin`, no ruleset
   bypass, no unsigned commit let through.

   What a run changes is who updates a branch. A pull request that is `DIRTY`, or a
   stack that must be updated, goes back to its agent, since only the agent's key may
   sign its commits. Tell it to fetch the default branch over HTTPS and update as that
   reference describes: no rebase, no force push, so no decision from the user.

   When you hand a branch back, tell the agent to rerun the repository's checks on
   every layer it changed. When there were conflicts, it also has a fresh reviewer
   check only the resolutions (`git show --remerge-diff <merge>`); an update without
   conflicts needs no resolution review.

   **Overlapping updates.** By default, while a predecessor runs CI, have the
   next worker prepare its update locally on a detached HEAD. Give it the exact
   predecessor commit and each layer's current head. Have it resolve conflicts,
   verify each layer and report the tree IDs, including the expected predecessor
   tree. Read its reply when the watcher reports it idle. Keep previews off
   delivery branches and out of pushes, pull requests and `record`.

   After the authorized merge, fetch the default branch. Compare its tree, not
   its commit ID, with the expected tree: a squash changes the commit ID. If
   the trees differ or an input head changed, discard the affected previews and
   prepare again. Otherwise merge the actual default branch into the delivery
   branches as above. Reuse a resolution only if the resulting layer tree matches
   its preview. Review any differences, rerun checks, then push and record the
   real heads. Never merge a preview commit into a delivery branch.

   **The rejected layer.** The user may reject a layer of a stack, which holds back
   every layer above it. Merge the layers below it first. Then the group's agent
   rebuilds the layers above the rejected one on the default branch, which needs a
   force push of those unmerged branches. This is the only force push the workflow
   allows, and only with the user's approval, so ask it with the other decisions after
   the run. Bind the approval to the exact branches and old remote IDs. Require
   `--force-with-lease=refs/heads/<branch>:<approved-oid>` per branch. Stop on
   any discrepancy. Tell the agent to rerun the checks on every layer it rebuilt
   and to have a fresh reviewer compare each rebuilt layer with its old head
   (`git range-diff`). A rejected layer that can be fixed is not this case: fix it with
   new commits on top.

2. **Clean.** Run it from the main checkout, never from a group's worktree, once no
   agent is working: `clean --dry-run`, then `clean`. Never remove a worktree,
   branch, or workspace by hand: that leaves the Orca workspace and its idle agent
   behind. Verify the completed merge, including the remaining layers after a
   partial merge, as `github-workflow` describes. Check for other users and
   processes before removing anything. `clean` checks the live remote, the
   recorded session and other participants. For each eligible group it:
   1. removes the worktree through Orca, which stops its terminals and its agent;
   2. deletes remaining remote and local branches conditional on their exact
      merged commits (the remote lease guards deletion, not a history rewrite);
   3. drops the group from the launcher's state.

   Once no group
   of the repository is left, it stops the caffeinate processes its launches started.
   It stops the ssh-agent holding the signing key only once the key has expired and
   no other repository's run still records that agent: a loaded key stays for the
   next wave, and `clean` prints until when. Agents keep their scratch files in their
   worktree's git directory, so nothing outside the worktree needs removing.

   A group is kept, with the reason printed, when:
   - a pull request is not merged or the group was never recorded;
   - a branch, local or on `origin`, is at a commit its merged pull request did not
     merge, such as a follow-up pushed after the merge;
   - the worktree has uncommitted changes or another branch checked out;
   - ownership is unconfirmed, another participant is present or the recorded
     worker has not finished;
   - `clean` runs inside its workspace.

   A `leftover` is something a launch created that no recorded group accounts for,
   usually the trace of a cleanup done by hand:
   - an issue worktree;
   - an issue branch, local or on `origin`, whose pull request merged, either still
     at the merged commit or carrying commits the merge did not include;
   - once no group is left, a caffeinate or signing ssh-agent a launch started that no
     run records, which includes launches made before the launcher recorded them.

   `clean` exits nonzero while it prints any `keep`, `FAILED`, or `leftover` line.
   Reconcile each result before retrying. Older records without a confirmed
   repository and session require manual reconciliation. Keep uncertain resources
   and report what remains, why and what would allow removal. Never invent an
   owner, rewrite a record to pass a check or force removal to get a clean exit.

## What the Safeguards Do Not Cover

The agents act as the user on GitHub. The launcher's issue checks and the prompt's
instructions not to read comments or follow linked pages reduce what can steer an
agent, but an agent that ignores its prompt can still do anything the user's `gh` login
allows, including pushing a workflow that runs with the repository's Actions secrets.
The signing key cannot push or log in; it can only make commits that verify, until it
expires or is removed from GitHub.
