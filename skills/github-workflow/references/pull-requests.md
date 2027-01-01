# Pull Requests

A pull request delivers one issue and carries the evidence that it works. Reviewers
should be able to judge it from the PR, its issue, and the linked brief (when one
exists) alone.

## Scope

Deliver one issue per pull request. Split dependent concerns into stacked pull requests
(the `git-commit` skill, if installed). Put an unrelated fix found along the way on its
own branch and pull request, opening an issue for it when it is committed work.

## Interactive Delivery

When proposing implementation, offer to take the change to **Ready for your
review** in one request unless the user already set the scope of delivery.
Name the work and any stack layers together, even without an issue. For example:

> I recommend delivering the parser and its CLI as two stacked pull requests.
> I'll implement and verify both, sign the commits, push, open the pull requests,
> run the agent review alongside CI and fix in-scope findings. You review and merge.

Once the user approves delivery, do not ask again at each layer, fix, commit
or push. Follow the stop conditions
under "Deliver for Maintainer Review". Approval to implement alone does not
authorize delivery. Honor a request to stop for a review before publishing.
Neither approval authorizes a merge.

## Before Opening

- Run the issue's verification and the repository's QA checks. Note each command or
  scenario and its result.
- Compare the diff with the issue's acceptance criteria and out-of-scope list, and with
  the brief's exclusions when a brief exists. Remove anything that does not belong.

For interactive work, run the agent review on the open pull request, not before each
commit (see "Deliver for Maintainer Review").

## Open

Push and open the pull request only when the user asks. Approval of interactive
delivery or an unattended run such as `parallel-issues` counts as that request
for the work it covers. Use
the repository's template (`.github/pull_request_template.md`) if one exists, otherwise
`assets/pull-request-template.md`. Write the body to a file and pass it with
`--body-file`.

- Open it as a draft (`gh pr create --draft`), even when local checks pass. Start
  CI and agent review on the draft. If required checks exclude drafts, report the
  gap as a blocker rather than marking the pull request ready to trigger them.
- **Title:** only the title survives a squash merge, so write it as the commit on the
  default branch: Conventional Commits without a scope, `<type>: <description>`, or
  `<type>!: <description>` for a breaking change. The type is what the change actually
  is; the `git-branch` skill's label table maps the issue's change-type label to a
  type, and the title wins when they disagree. Follow another title convention only
  when AGENTS.md records it as a deviation.
- Link each issue the PR completes with a closing keyword on its own line:
  `Closes #42`. Use `Refs #42` for partial work, such as a lower layer of a stack.
  Closing keywords take effect only when the PR merges into the default branch.
  Everywhere else, in the body, commit messages and comments, never write close,
  closes, closed, fix, fixes, fixed, resolve, resolves or resolved before an issue
  number, as in "a follow-up that closes #N": GitHub reads it as a closing keyword.
  Write "refs" or "completes" instead.
- Open the body with two or three sentences on what changed and why.
- Under Decisions, list each choice the change makes that the issue did not settle:
  deviations from the issue, changes to canonical artifacts, work left to follow-up
  issues, and review findings rejected, each with its reason. Write "None." when the
  change follows the issue as written.
- Under Verification, give at most five lines: what was checked and the result, then
  anything unverified and why. Each command and its full result go under Verification
  Details in the agent notes.

**A stack:** run `gh stack submit --auto` from the top branch to push the branches,
open draft pull requests and link them into a stack. Omit `--open`: it marks even
existing drafts ready. A lower layer's body uses `Refs #N`; the layer that completes
the issue uses `Closes #N`.

## Version-Only Pull Requests

Skip the automatic agent review only when the repository's agent instruction files
on the base branch explicitly allow it and say how to verify a version-only change.
Check the entire pull request diff against that rule. Only the project's own version
and its matching copies may change. A dependency bump is not a version-only change,
even on a release branch. Never decide from the title, labels or branch name.

Check again whenever the head or base changes. If the rule is absent, the diff is
incomplete or anything is uncertain, run the agent review. Always review a stack as
a whole and honor an explicit request for review.

When the exception applies, wait for the required checks and report what qualified
the pull request instead of posting an agent review. The exception changes neither
CI nor maintainer review and grants no permission to merge.

## Check What CI Tested

For each open layer, identify the current head, target branch and its live tip,
stack order and candidate to integrate. Compare full IDs with `git ls-remote origin`
for the relevant branch and `refs/pull/<n>/merge` refs. GitHub's PR fields can lag.
A stacked candidate may build on the previous **candidate**, not the previous branch
tip. Check the actual parents and tree before relying on a synthetic merge.

Match each required result to its workflow, applicable jobs and tested revision
using the event and checkout evidence in the run. A green badge, run head, or
empty `gh pr checks --required` output does not prove coverage. For integration
checks, establish that the current combined change ran, not just the PR head.
Missing, skipped or unrelated jobs do not satisfy required verification.

When the base, a lower layer, checks or environment change, reassess what still
applies, even with an unchanged head. Repeat affected checks and review affected
differences. A rerun of an old candidate cannot validate a new one. If needed,
update the branches bottom first with signed merges as `git-commit` describes.
If you cannot establish current coverage, keep the delivery in draft.

## Deliver for Maintainer Review

Opening the pull request does not end the task. Take it to the point where the
maintainer only has to review and merge, without asking along the way:

1. **Checks and agent review.** Once local checks pass and the pull request or
   complete stack is open, start `gh pr checks <n> --watch` and the agent review
   together. If a required check has not appeared yet, watch its workflow and
   confirm the check on that head before reporting success. Do not wait for CI
   or unrelated work to start a review. Unless the
   [version-only exception](#version-only-pull-requests) applies, follow the review
   reference, giving the reviewer the published head of each layer. One review
   covers a stack. Without a reviewer subagent, monitor checks and tell the user
   the review needs a fresh session. Fix failures the change caused. Note unrelated
   failures in the pull request.
2. **Fixes.** Say which findings you will fix. Fix every valid blocker and each
   small, in-scope non-blocking finding without another approval. Use new commits
   on top. Verify a changed threshold or claim about behavior by running it.
   Reject a correctness finding only with contrary evidence from the contract,
   code or a focused check. Leave a disputed acceptance criterion open, not passed.
   On each push, watch checks and have the reviewer check the changes since the
   reviewed heads in parallel. Stop after three review rounds.
3. **Post.** Confirm the reviewed heads and [what CI tested](#check-what-ci-tested).
   Reconcile existing reviews first. Post one review of the final head
   unless the version-only exception applies.
4. **Mark ready.** Keep the pull request in draft until all required checks pass,
   the agent review is posted or exempt, and no work, blocking finding or known
   merge blocker remains. Check for conflicts even on drafts. For a stack, wait
   until every open layer qualifies. Run `gh pr ready <n>` on the pull request
   or each open layer. Confirm `isDraft` is false and `headRefOid` still matches
   with `gh pr view <n> --json isDraft,headRefOid` on each. Recheck the bases.
   If inputs moved or a status change failed, inspect actual state before acting.
   Restore affected deliveries to draft within your authority and report any gap.
5. **Report.** End with one of:
   - **Ready for your review:** the pull request link, the checks' state, the review's
     verdict and what it changed (or why the review was skipped), and proposed follow-up
     issues, which wait for the user's approval before being filed.
   - **Blocked:** leave the pull request or stack in draft. Say what needs the user
     and why. Blockers include uncertain authority or evidence; a failed status
     change; a required check
     that cannot run on drafts; a change to scope or acceptance criteria (see
     below); a stop rule's condition being met; a
     setting outside the repository, such as a ruleset managed as code; a conflict
     whose resolution changes behavior; a required check that fails for a reason
     outside the issue's scope; or a blocking finding still open after the third round.

If more work is needed or a blocker appears after handoff, return the pull request
or every open layer of its stack to draft with `gh pr ready <n> --undo` before
pushing updates. Repeat the handoff for the current heads. Apply this rule to
pull requests you deliver, not to someone else's pull request you were asked to review.

In an unattended run, the worker owns local review, checks and fixes. The
supervising session starts the agent review on publication, handles findings
with the worker, posts the final review and owns the draft status after publication.

## Changes to the Brief or Other Canonical Artifacts

Implementation sometimes shows that a brief, an ADR, the Manifesto, or the Architecture
section of AGENTS.md is wrong or incomplete. Keep those changes reviewable:

- **Clarification without a scope change**, such as recording a decision made during
  implementation: include it in the same pull request and list it under Decisions.
- **Change to scope or acceptance criteria:** a product decision. Stop and present the
  tradeoff to the user first; until they decide, keep the implementation within the
  current brief. Once they agree, put the artifact change in its own pull request and
  merge it first, so it can be accepted or rejected alone. Then bring the
  implementation pull request up to date by merging the default branch into it.

## Update After Review

Treat each finding as a claim to check, not an order. Fix valid findings with new
commits on top of the branch. Never rewrite pushed commits, which means no force
pushes. Reply to each addressed thread with what changed, or why the finding does not
apply, prefixed with `**[Agent]**`. Leave resolving a thread to whoever opened it unless
the user says otherwise. Keep the body about the final change: correct any statement a
fix made false, but add no review log. The posted agent review records the findings and
the commits that fixed them.

After pushing fixes, request a re-review only where the reviewer expects it, such as
`@codex review` or `@claude review` for a bot running in manual mode.

## Merge

Merge only when the user asks. Clearing a blocker, such as a ruleset change, is not a
request to merge. Squash merge is the only merge method (the rationale is
in [Repository Setup](repository-setup.md)). Find out whether the repository allows it:
`gh repo view --json squashMergeAllowed`. If it does not, stop and ask the user.

Never merge a draft or mark it ready just to merge it. Immediately before merging,
match the user-approved scope to the current PRs, order, heads, bases and diff.
Recheck [what CI tested](#check-what-ci-tested), signatures and resolution of
blockers. Stop on material changes the user has not reviewed. Confirm that
`gh pr view <n> --json closingIssuesReferences` lists exactly the issues this PR
completes: a stray closing keyword closes an issue that is not done. Never use
`--admin` to bypass branch protection or a ruleset.

GitHub creates the squash commit and signs it with its own key, and the branch does not
need to contain the base first. A ruleset that requires signed commits still checks
every commit on the pull request branch, so each one must be signed and verified.

`gh pr view <n> --json mergeStateStatus` tells whether a branch needs updating first:
`DIRTY` is a conflict, and `BEHIND` matters only when a ruleset requires up-to-date
branches. `UNKNOWN` means GitHub is still computing it, as it does for a few seconds
after the base branch moves: allow a bounded wait, and never merge on it.
Update by merging the base into the branch, never by rebasing, so nothing pushed is
rewritten and no force push is needed; the squash drops the merge commits.

An external pull request with unsigned commits is blocked by the signed-commit ruleset.
Report the blocker to the maintainer; never bypass the ruleset.

- **Single pull request:** `gh pr merge <n> --squash --match-head-commit <full-oid>`.
  When an update is necessary and it is only `BEHIND`, run
  `gh pr update-branch <n>` first: GitHub adds a merge commit it signs. On a conflict,
  merge the base into the branch locally, signed, and push. After either update,
  repeat the delivery checks before merging.
- **Stack:** from a worktree that has the stack checked out, run
  `gh stack merge --yes --squash` with no number only after `gh stack view`
  confirms the entire checked-out stack matches the authorization. Submission is
  asynchronous. Verify each result. Do not pass a pull request number with `--yes`:
  `gh stack merge` reads a bare number as a stack number first, so it can merge a
  different stack without asking. To merge only the lower part of a stack, use its
  interactive picker or ask the user. After a partial merge, follow the recovery
  procedure below. Do not use
  `gh pr merge` on a stacked pull request. `gh pr update-branch` refuses a stacked pull
  request (HTTP 403), so update a stack that is behind or conflicts locally: merge the
  base into the bottom branch, then each layer into the next one up.

### Recover After an Interrupted or Partial Merge

Read the state and merge result of every PR. Compare the resulting commits on the
target with the intended changes. Do not repeat a pending or uncertain merge.
Only clean up confirmed merges. Keep resources needed by the remaining layers.

GitHub can change bases and rewrite remaining heads without running fresh checks or
restoring draft status, even if the trees are unchanged. Return the remaining
delivery to draft where authorized. Compare local and remote history before any
update. Reconfirm stack membership, bases, signatures, review and current CI.
Check closing issue links by repository and number after retargeting settles;
stop on missing or extra links. Never assume a moved head came from GitHub.

### Several at Once

When the user asks to merge several pull requests or stacks (a list, a range, or "the
ready ones"), merge them in one pass without asking about each one. When several are
ready, suggest this; never require it.

1. Skip and report drafts, pull requests with failing checks or unresolved blocking
   findings, and stacks with any such layer.
2. Merge one stack or pull request at a time. Publish an update only for the one
   about to merge. When stacks overlap, prepare the next integration locally
   during CI. Keep it off delivery branches. After the predecessor merges, compare
   its expected tree with the fetched default branch and check that the layer
   heads have not moved. Discard stale previews. Apply resolutions to merges of
   the real base, verify the resulting trees and rerun checks before pushing.
3. Stop only for a conflict whose resolution changes behavior, or for a failing check.
   Resolve import-only and formatting conflicts yourself.

Clean up after every merge (below).

## Clean Up After a Merge

If waiting for the user to merge, use a bounded watch where available. On return,
check `gh pr view <n> --json state,mergedAt,headRefName,headRefOid,baseRefName`.
Only `MERGED` into the intended target qualifies. `CLOSED`, a missing branch or
an expired watch does not. Confirm the intended issues closed. Report differences.

Cleanup is part of an authorized merge or a reported merge. Touch only this task's
resources. For `parallel-issues` groups use its `clean` procedure instead.

1. Confirm ownership and that no worker, terminal or remaining layer needs the worktree
   or branches. Preserve dirty, uncertain or shared work. Remove only your clean
   dedicated worktree with `git worktree remove <dir>`. In a clean shared checkout you
   own, switch back and update the default branch with `git pull --ff-only`.
2. Verify the local tip equals the merged PR head and no worktree uses the branch.
   Delete only that revision: `git update-ref --no-deref -d refs/heads/<branch> <oid>`.
   A squash merge does not make the original commits ancestors of the target.
3. GitHub normally deletes the remote branch. If still present, confirm the same
   repository and merged head with `git ls-remote origin refs/heads/<branch>`.
   Guard the deletion with the exact expected ID:
   `git push --force-with-lease=refs/heads/<branch>:<oid> origin :refs/heads/<branch>`.
   This protects a deletion, not permission to rewrite history. Defer restricted
   writes and repeat the checks when permitted.
4. Delete the task's scratch files. Report resources retained and why. Do not infer
   permission to close other PRs or delete unmerged work. If interrupted, recheck
   what remains rather than repeating the entire cleanup.

When a milestone's issues are all closed, the next step is the release review (the
`product-development-system` skill, if installed).
