# Implementation

The [workflow](workflow.md) describes how I want to work. This guide maps it to the
skills in this repository. Start with the activity you need, then follow the link to
the procedure. The [README](../README.md#installation) covers installation.

I use [omp](https://omp.sh) to run agents, [Orca](https://orca.dev) to manage their
workspaces and GitHub to track commitments and proposed changes. I initiate research
and choose work across projects. Installing these skills does not schedule work or
authorize an agent to publish it.

## Who Owns Each Step

| Activity | Where to start today |
| --- | --- |
| Select | Use [portfolio](../skills/portfolio/SKILL.md) to compare priorities and prepare a decision list. Use [research](../skills/research/SKILL.md) for a bounded investigation or go directly to a [specialist](#specialist-investigations). |
| Commit to an outcome | Use [product-development-system](../skills/product-development-system/SKILL.md) for product scope and release planning, then [github-workflow](../skills/github-workflow/references/issues.md) for issues, triage and dependencies. |
| Deliver one change | Start with [github-workflow](../skills/github-workflow/references/pull-requests.md). [git-branch](../skills/git-branch/SKILL.md) owns names and change types. [git-commit](../skills/git-commit/SKILL.md) owns splitting, signing and building stacks. |
| Deliver a batch | Use [parallel-issues](../skills/parallel-issues/SKILL.md) for an approved set of issues in one repository. It uses the same Git and GitHub skills as interactive work. |
| Assess a delivery | Follow [Agent Review](../skills/github-workflow/references/review.md). A fresh reviewer assesses the published change or stack against the commitment. |
| Accept and integrate | The maintainer decides. [Merge](../skills/github-workflow/references/pull-requests.md#merge) covers eligibility, squash merges and cleanup. |
| Release | [Release Review](../skills/product-development-system/references/release-review.md) compares outcomes with the plan. Follow the project's own build, publication and consumer verification procedures. |
| Improve the workflow | [retro](../skills/retro/SKILL.md) examines sessions, traces friction to its source and proposes changes for approval. |

### From Evening Questions to Morning Decisions

Start manually in a private coordinating session. Supply the priorities and evidence
or name the sources the agent may read. For example:

1. **Select:** Which uncertainty most affects tomorrow's choice? Use only the two
   project summaries I supplied. Recommend one question. Don't start the investigation.
2. **Investigate:** Research that question for up to 20 minutes. Use the supplied
   reports and at most three public primary sources. No execution, purchases or writes.
   Stop when the evidence distinguishes the options. Return a recommendation here.
3. **Decide:** Prepare one morning brief. I can review one change tonight. What should
   I approve, what should wait and what would an approval authorize?

For a reusable setup, name one private knowledge location in the maintainer's
instructions. In a private Markdown repository, start with one `portfolio.md` per
portfolio, for example `personal/portfolio.md` and `business/portfolio.md`.
Record goals, constraints and links to active projects.
Add a `research/` directory under a portfolio only when retaining its first report.
Keep the two contexts separate even when the maintainer reads one combined view.
Verify the destination and permission before storing anything. Without a configured
location, use supplied context and return results in the session. Installing a skill
does not create a repository or migrate private material.

### Specialist Investigations

| Question | Skill |
| --- | --- |
| Would another dependency serve the project better? | [dependency-alternatives](../skills/dependency-alternatives/SKILL.md) |
| Do the project's configuration and documentation agree? | [project-review](../skills/project-review/SKILL.md) |
| What should change across a Python codebase? | [python-codebase-review](../skills/python-codebase-review/SKILL.md) |
| Where does a Python workload spend its time? | [python-profiling](../skills/python-profiling/SKILL.md) |
| Do the findings in an existing report hold up? | [review-verification](../skills/review-verification/SKILL.md) |

Use [uv](../skills/uv/SKILL.md) for Python package management. Checking a research
report with `review-verification` serves a different purpose from reviewing a pull
request against its issue.

## Where to Find the Facts

| Record | Current home |
| --- | --- |
| Product direction and rationale | The project's Manifesto, Product Map, optional briefs and ADRs in Git. See [Artifact Locations](../skills/product-development-system/SKILL.md#artifact-locations). |
| Priorities and reusable research | The configured private knowledge location, by portfolio. Daily views are generated, not stored as a separate history. |
| Uncommitted ideas | The Parking Lot: GitHub Discussions for public ideas or the configured private location otherwise. |
| Commitments | GitHub milestones, one per release, and their issues. A milestone records scope, not permission to launch agents. |
| Assignment and authority | The maintainer's instructions and explicit approval in the coordinating session. Preserve the approved scope and limits when handing work to another session. |
| Work in progress | Orca worktrees and terminals, local branches and the batch launcher's records. A worker's status describes execution, not approval. |
| Delivery evidence | Pull request description, diff, reviews and CI results. Agent notes hold verification detail below the summary. |
| Integration and distribution | Commits on the destination branch, then the project's release records and the actual distribution destinations. |

The **default branch** is usually `main`. The **trunk** is the branch the bottom pull
request of a stack targets. A **squash merge** integrates one pull request as a single
commit. The **split check** decides which changes belong together before committing.

An **untriaged** issue has the `triage` label. An **accepted** issue has no `triage`
label and no milestone. A **committed** issue belongs to a milestone. Acceptance of an
issue means the request is valid; acceptance of a delivery means the maintainer has
judged the result. The issue's change-type label determines its branch type.

Personal policies belong in personal instructions. Keep project-specific commands,
constraints and the Architecture section in agent instruction files (AGENTS.md,
CLAUDE.md). Record exceptions and their reasons under **Deviations From the Shared
Workflow**. The project's instructions take precedence over a skill's defaults.

## Execution and Coordination

For one change, an interactive session can take a request through implementation,
checks and independent review. Ask for delivery through maintainer review if that is
the intended stopping point. A repository that specifies straight-to-main delivery
skips pull requests and the review that depends on them. This repository uses that
exception.

For unattended work, `parallel-issues` uses a Python launcher and Orca. A batch is the
approved set of issues. Each group gets one worktree and agent. The launcher starts
eligible groups together in a wave. Each group delivers a stack, one layer per issue,
bottom first. Besides dependencies, the skill groups issues that would otherwise
compete to edit the same files. The supervising session coordinates review and draft
status. Use that session for decisions rather than typing into a worker terminal.

The launcher works within one repository. For work spanning repositories, keep one
coordinating session responsible for the order of changes and the checks between
projects. The shipped launcher does not manage a portfolio, initiate work on a schedule
or provide a separate queue for deferred publication.

## Checking a Delivery

Use `is:pr is:open draft:false` to find candidates for maintainer review. Check the
actual evidence before deciding. The following distinctions matter even when a pull
request looks ready:

- **Implementation and assessment.** The unattended worker's local review precedes
  publication. The independent agent review covers the published delivery. A hosted
  bot review is optional. None of these grants permission to merge.
- **Branch and proposed merge.** A GitHub Actions `pull_request` workflow filtered on
  `main` can cover every layer of a
  [native stack](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/optimizing-ci-for-stacked-pull-requests)
  whose trunk is `main`. Check job conditions and actual runs on drafts. A skipped or
  missing job cannot establish that its tests passed.
- **Current head and current result.** The PR base tip names the underlying branch
  revision. On an upper layer, the first parent of the proposed merge can instead be
  the preceding layer's proposed merge. A lower-layer update can change the combined
  tree while the upper head and its green check stay the same. Compare the tested
  candidate with the current one. If coverage is uncertain, update the dependent
  layers and verify again.
- **Readiness and integration.** After a partial merge, check the remaining heads,
  bases, issue links and checks again. GitHub can replace heads without returning the
  pull requests to draft. Confirm which changes reached the default branch and which
  issues closed before cleaning up.

These are checks for the person or agent coordinating delivery. The current skills
do not enforce all of them. A successful CI run also says nothing about whether the
repository requires that check to merge.

## Recovery and Troubleshooting

| Symptom | Where to look first |
| --- | --- |
| A worker appears idle or a session ended | Use [While It Runs](../skills/parallel-issues/SKILL.md#while-it-runs) to reconcile the assignment with worker state and published heads before replacing it. |
| A review checkout contains the wrong revision | Pin the checkout to the confirmed commit ID. Concurrent fetches in the same checkout can replace `FETCH_HEAD`. |
| Signing or publication is unavailable | Check the [signing key](../skills/parallel-issues/SKILL.md#signing-key) and applicable permissions. Preserve local work. Do not substitute another identity. |
| An integration command stopped before reporting success | Check the destination branch and pull request state before retrying. A closed pull request need not have merged. |
| Cleanup reports work it cannot remove | Use [After the Run](../skills/parallel-issues/SKILL.md#after-the-run) for launcher-owned groups. Preserve active worktrees, uncommitted changes and branches at unexpected commits. |
| A release reached only some destinations | Compare candidate identity and actual availability at each destination before resuming the project's release procedure. |

## GitHub Setup

[Repository Setup](../skills/github-workflow/references/repository-setup.md) covers
merge methods, rulesets, labels, templates and Dependabot. Check the actual settings
and available protections on each repository. Use the project's configuration source
for changes: a project template may own files and infrastructure as code may own
settings, labels and rulesets. Do not edit managed settings directly on GitHub.

## Local Setup

Install only what the skills you use need. For unattended work, follow
[Before the First Run](../skills/parallel-issues/SKILL.md#before-the-first-run) for
repository access, signing, credential preparation and workspace requirements.

| Tool | Needed by | Purpose |
| --- | --- | --- |
| [Git](https://git-scm.com) with SSH commit signing | `git-commit`, `github-workflow`, `parallel-issues` | Sign commits and manage branches and worktrees. GitHub signs squash merges. |
| [GitHub CLI](https://cli.github.com) (`gh`) | `github-workflow`, `git-commit`, `parallel-issues` | Work with GitHub issues, pull requests and repository settings. `parallel-issues` requires the `workflow` scope so agents can push workflow changes. |
| [github/gh-stack](https://github.com/github/gh-stack) | `git-commit`, `parallel-issues` | Build and submit native GitHub stacks. |
| [Orca](https://orca.dev) | `parallel-issues` | Run a worktree and terminal for each group. |
| [1Password CLI](https://developer.1password.com/docs/cli) (`op`) | `parallel-issues` | Load the agent's signing key during interactive preparation. |
| Python 3.10+ | `parallel-issues`, `retro` | Run the launcher and session digest scripts. |
| [omp](https://omp.sh) | `parallel-issues`, `python-codebase-review`, `retro` | Run agents and reviewer subagents, or provide session transcripts for analysis. |
| [uv](https://docs.astral.sh/uv/) | `uv`, `python-profiling` | Manage Python packages and discover interpreters. |
| Bash and uv-managed CPython 3.15; on macOS, `codesign` and `plutil` | `python-profiling` | Run the optional Tachyon launcher. |
| [pyperf](https://pyperf.readthedocs.io/) | `python-profiling` | Compare benchmark results when needed. |
| ruff, a type checker and pytest | `python-codebase-review` | Establish a baseline with the project's tools. |

## Planned Changes

These names describe the intended replacements and additions. They are **not
available to install** from this repository today.

| Planned skill | Responsibility | What to use until then |
| --- | --- | --- |
| `git-workflow` | Combine Git operations and signing guidance. | `git-branch` and `git-commit`. |
| `delivery` | Coordinate one or more authorized assignments, including local work awaiting publication. | Interactive delivery and `parallel-issues` for eligible batches. |

Moving existing private knowledge to versioned Markdown is a separate decision.
The plan also calls for shared release recovery guidance in `github-workflow`.
Project-specific distribution
steps stay with the project. Scheduled work still needs a way to enforce execution
limits. A completion notification alone does not establish that a request for input
will reach the maintainer or that a reply will resume the right assignment.

When replacing a component, check its safeguards and recovery behavior before removing
it. Update callers, setup links and installed copies together. `just install` copies
current skills but leaves other directories alone. Retire only the named obsolete
copies and check discovery in a fresh session. Keep unrelated skills intact.
