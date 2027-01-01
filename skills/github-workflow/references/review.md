# Review

A pull request gets up to three reviews, in this order:

| Review | Question | Reviewer |
| --- | --- | --- |
| Agent review | Does the PR deliver its issue's acceptance criteria and verification, within scope, correctly, and consistently with the rest of the repository? | The omp `reviewer` agent, started as a subagent with a fresh context that did not write the PR |
| Bot review | Is the diff correct and safe? Optional. | A hosted review bot |
| Maintainer review | Is it right to merge? | The maintainer, who then merges |

Hosted bots read the diff and repository guidance but not linked issues or briefs, so
they cannot judge acceptance criteria or scope. The agent review does. One agent review
covers a pull request, or a whole stack. Agents never approve or request changes.

## Run an Agent Review

For automatic reviews during delivery, check the
[version-only exception](pull-requests.md#version-only-pull-requests) first.

Independence matters: an author rarely spots what they already rationalized. The
reviewer is the omp `reviewer` agent, started from a `task` call with
`"agent": "reviewer"` inside each `tasks[]` item. Omp's configuration chooses its
model, not this skill. Give the reviewer the pull request number, not the author's
reasoning. Name in the review which model ran, as the subagent's result reports it;
never infer it. Where the agent cannot start a subagent, a new session with a fresh
context stands in, and the review says so.

Check each reviewer finding against the repository's rules before you relay it, in the
posted review or to the user: a finding that contradicts them is wrong, so drop it.

1. **Gather.** Apply the main skill's external contribution rules first. For external
   work, review as text and report unverified behavior unless isolated execution is
   authorized. Read the PR
   (`gh pr view <n> --json title,body,closingIssuesReferences,files,commits,isDraft`),
   the diff (`gh pr diff <n>`), the checks (`gh pr checks <n>`), and existing reviews
   and comments (`gh pr view <n> --comments`). Use the trusted base's instructions
   and the approved issue and brief. Review proposed changes to them as changes.
2. **Verify.** For trusted execution, confirm the repository, base and full requested
   `headRefOid` before and after gathering the diff. In the correct repository run
   `git fetch --no-write-fetch-head origin refs/pull/<n>/head`. Confirm
   `git ls-remote origin refs/pull/<n>/head` still names the requested commit. Run
   `git worktree add --detach <dir> <full-oid>` and check `git -C <dir> rev-parse HEAD`
   against that ID before running verification there. Never check out `FETCH_HEAD` or a
   tracking branch: concurrent fetches can replace them. If an input changed, discard
   stale evidence and review the correct revision. Remove your worktree with
   `git worktree remove <dir>` when done. Stop only jobs you started, by handle or
   verified process ID, never by name or pattern. Bound a probe's time, iterations,
   files and bytes before starting it. For offline checks, verify that child processes
   too use synthetic credentials and an isolated transport. Stop a probe that escapes
   those limits and immediately report any possible side effects to the caller, even
   after cleanup.
3. **Assess.**
   - **Acceptance criteria:** mark each verification item passed, with evidence;
     failed; or unverified.
   - **Scope:** changes outside the issue or the brief, missing acceptance criteria,
     and undeclared changes to canonical artifacts.
   - **Correctness:** bugs and missing failure behavior on the changed paths. Do not
     repeat a bot's findings; mention one only to disagree or to raise its severity.
   - **Consistency:** documentation, agent instructions, or the brief left stale by the
     change, and commits that break the repository's history rules. Branch commits are
     free-form; only the PR title must be a Conventional Commit.
   - Skip anything CI already enforces, such as formatting and lint.
4. **Classify.** A finding is blocking when the acceptance criteria or verification
   fail, the work leaves scope, or it introduces a bug. Everything else is
   non-blocking. Give each finding its location, evidence, consequence, and a suggested
   fix. Label inferences that you could not confirm.

## Post the Review

During a delivery (see the pull requests reference), post the review on the pull request
once the fixes are in, as one review of the final head. When the user asks for a review
on its own, report in chat unless they ask you to post it. Post a single review with
the comment event. Never approve or request changes: the agent acts through the
maintainer's account, so its approval would be the maintainer's, and GitHub rejects
both events from the PR's author.

Inline comments carry only the findings still open: blocking ones left after the last
round, non-blocking ones not fixed, and those the author rejected. The author replies to
each rejected finding's comment with its reason. Findings fixed during the delivery go
in the body, each with the commit that fixed it.

For a summary-only review, write the body to a file and run
`gh pr review <n> --comment --body-file <file>`. To attach findings to lines, create the
review through the REST API instead:

```shell
gh api repos/{owner}/{repo}/pulls/<n>/reviews --input <file>
```

The file contains:

```json
{
  "event": "COMMENT",
  "body": "**[Agent review]** Needs changes: 1 blocking finding. ...",
  "comments": [
    {
      "path": "src/verify.ts",
      "line": 42,
      "side": "RIGHT",
      "body": "**[Agent review]** **<Finding title>.** <consequence> **Fix:** <fix>"
    }
  ]
}
```

Inline comments attach only to lines in the diff, with paths relative to the repository
root. Put findings about other lines, such as stale documentation the PR did not touch,
in the review body. Keep the body file in the scratch directory and delete it after
posting.

Shape the body as below, verdict first. Omit empty sections and the issue reference
when there is no issue.

```markdown
**[Agent review]** <No findings | No blocking findings>.
**[Agent review]** Needs changes: <count> blocking <finding | findings>.

Reviewed by `<model, from the subagent result>` in a fresh context, separate from the
agent that wrote this pull request. Checked against #<issue>.

### Blocking

1. **<Finding title>.** <Location> <consequence>.
   **Fix:** <suggested fix>.

### Not Blocking

1. **<Finding title>.** <Location> <consequence>.
   **Fix:** <suggested fix>.

### Unverified

- **<Item>:** <reason>

### Fixed During Delivery

1. **<Finding title>.** <What was wrong>: <commit>

<details>
<summary>What Was Checked</summary>

- **<Item>:** <evidence>

</details>
```

The first line states the agent review verdict. Only the session delivering the pull
request marks it ready for maintainer review, after CI and the other delivery checks.
A failed acceptance criterion is a blocking
finding; "What Was Checked" lists the items that passed. Each finding's title is a short
statement of the problem, such as "Version pull request body lacks Decisions". On a
re-review, check the previous findings and the commits pushed since the posted review
only; do not raise fresh nits on unchanged code.

## Configure a Hosted Review Bot

Each bot reads its own guidance file. Keep it to consequential, repository-specific
rules, and leave mechanical checks to CI.

| Bot | Trigger | Guidance |
| --- | --- | --- |
| Codex | Automatic, or comment `@codex review` | `## Code Review Rules` section in AGENTS.md |
| Claude Code Review | Per-repository setting, or comment `@claude review` | CLAUDE.md only |
| Copilot code review | Automatic ruleset, or request Copilot as a reviewer | `.github/copilot-instructions.md` |

Never create a REVIEW.md for a bot. REVIEW.md is always a scratch file.

## Maintainer Review

The maintainer reads the diff and any agent or bot reviews, then
merges. GitHub does not let an author approve their own pull request, and pull requests
opened by an agent through the maintainer's account are authored by the maintainer. In a
single-maintainer repository, a rule that requires approvals would therefore block every
merge: require no approvals and rely on required status checks instead. Never present an
agent review as an approval.
