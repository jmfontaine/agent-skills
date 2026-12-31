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
3. **Post.** Confirm that the review and required checks cover the current heads.
   If a head moved, check the new changes first. Post one review of the final head
   unless the version-only exception applies.
4. **Mark ready.** Keep the pull request in draft until all required checks pass,
   the agent review is posted or exempt, and no work, blocking finding or known
   merge blocker remains. Check for conflicts even on drafts. For a stack, wait
   until every open layer qualifies. Run `gh pr ready <n>` on the pull request
   or each open layer. Confirm `isDraft` is false and `headRefOid` still matches
   with `gh pr view <n> --json isDraft,headRefOid` on each. If a head moved,
   return the delivery to draft and check the new changes. If a status change
   fails, restore any layers already marked ready to draft and report the failure.
5. **Report.** End with one of:
   - **Ready for your review:** the pull request link, the checks' state, the review's
     verdict and what it changed (or why the review was skipped), and proposed follow-up
     issues, which wait for the user's approval before being filed.
   - **Blocked:** leave the pull request or stack in draft. Say what needs the user
     and why. Only these stop a delivery: a failed status change; a required check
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

Never merge a draft or mark it ready just to merge it. Before merging, confirm
that checks pass (`gh pr checks <n>`), blocking findings are
resolved, and the user has reviewed the PR. Confirm that
`gh pr view <n> --json closingIssuesReferences` lists exactly the issues this PR
completes: a stray closing keyword closes an issue that is not done. Never use
`--admin` to bypass branch protection or a ruleset.

GitHub creates the squash commit and signs it with its own key, and the branch does not
need to contain the base first. A ruleset that requires signed commits still checks
every commit on the pull request branch, so each one must be signed and verified.

`gh pr view <n> --json mergeStateStatus` tells whether a branch needs updating first:
`DIRTY` is a conflict, and `BEHIND` matters only when a ruleset requires up-to-date
branches. `UNKNOWN` means GitHub is still computing it, as it does for a few seconds
after the base branch moves: query again until it changes, and never merge on it.
Update by merging the base into the branch, never by rebasing, so nothing pushed is
rewritten and no force push is needed; the squash drops the merge commits.

An external pull request with unsigned commits is blocked by the signed-commit ruleset.
Ask the maintainer to merge it; never bypass the ruleset.

- **Single pull request:** `gh pr merge <n> --squash`. When it is only `BEHIND`, run
  `gh pr update-branch <n>` first: GitHub adds a merge commit it signs. On a conflict,
  merge the base into the branch locally, signed, push, and wait for the checks.
- **Stack:** from a worktree that has the stack checked out, run
  `gh stack merge --yes --squash` with no number. It merges every pull request of the
  stack in one all-or-nothing operation, one squashed commit each, through GitHub's
  asynchronous merge API. Do not pass a pull request number with `--yes`:
  `gh stack merge` reads a bare number as a stack number first, so it can merge a
  different stack without asking. To merge only the lower part of a stack, use its
  interactive picker or ask the user. After a partial merge, GitHub re-targets the
  lowest unmerged layer at the base and rebases the layers above it. Do not use
  `gh pr merge` on a stacked pull request. `gh pr update-branch` refuses a stacked pull
  request (HTTP 403), so update a stack that is behind or conflicts locally: merge the
  base into the bottom branch, then each layer into the next one up.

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

When the user is the one to merge, do not ask them to report it. If you can run a
background job (omp's `bash` with `async`, for example), start one that runs
`gh pr view <n> --json state` every minute until it prints `MERGED` or `CLOSED`, end the
turn, and run the cleanup and any next steps when it returns. Otherwise, ask the user to
say when the pull request is merged.

Cleanup is part of the merge. Run it without asking after each merge, whether you
merged or the user says they did. For a stack, apply it to every merged layer.

1. Confirm that the linked issues closed.
2. If the work happened in its own worktree, remove it: `git worktree remove <dir>`.
   Otherwise switch to the default branch and run `git pull --ff-only`. Uncommitted
   changes that are not yours travel with the switch. If they block it, leave them and
   the branch in place, and report both.
3. Delete the local branch when its tip is the head the pull request merged with
   (`gh pr view <n> --json headRefOid`): `git branch -D <branch>`. `git branch -d`
   refuses, because a squash merge leaves the branch's commits off the default branch.
   A branch at another commit, such as a follow-up pushed after the merge, stays and is
   reported.
4. The repository deletes the remote branch on merge. If it is still there at the
   merged head, delete it: `git push origin --delete <branch>`.
5. Run `git fetch --prune` and delete the task's scratch files.
6. Close the pull requests this task opened that the merge superseded, and delete their
   branches:
   `gh pr close <n> --delete-branch --comment "**[Agent]** Superseded by #<m>."`.

Touch only what this task created. Another session's branch, worktree, pull request, or
uncommitted changes stay as they are; list them in the report. Groups that the
`parallel-issues` skill launched are removed with its `clean` command, never by hand.
When agent instruction files defer GitHub writes, do the local steps now and the remote
ones once allowed, without asking.

When a milestone's issues are all closed, the next step is the release review (the
`product-development-system` skill, if installed).
