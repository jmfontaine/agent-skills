#!/usr/bin/env python3
"""Run one coding agent per group of GitHub issues, each group as a stack of PRs.

    parallel_issues.py launch --dry-run 14,27 13
    parallel_issues.py launch 14,27 13 [--agent omp] [-- AGENT_ARGS...]
    parallel_issues.py record          # run by the agent, inside its worktree
    parallel_issues.py status [--wait [--interval SECONDS] [--timeout HOURS] | --ack]
    parallel_issues.py clean [--dry-run]
    parallel_issues.py key [--load [--refresh] | --unload]
    parallel_issues.py env             # export lines: sign and push as the agents do
    parallel_issues.py exec -- COMMAND [ARGS...]   # run COMMAND with that environment

Each ``launch`` argument is a group: comma-separated issue numbers, bottom of the
stack first. Run ``launch``, ``status`` and ``clean`` inside a clone of the GitHub
repository that is an Orca project, with Orca running. A dry run does not need Orca.

``launch`` refuses issues that are not open, not written by the authenticated
GitHub user, or edited by anyone else. For each group it creates an Orca worktree on
the first issue's branch, as a child of the main checkout's workspace, records the
group in ``<git common dir>/parallel-issues.json``, and starts the agent in a new
Orca terminal of that worktree. The terminal's shell exports what ``env`` prints and
runs the agent with the prompt (``assets/prompt.md``), kept in ``PROMPT_FILE`` in
the worktree's git directory, as its first message.
The issue text and the user's own comments go into the prompt; nothing else from
the issue does.

Agents run unattended. Prepare signing with ``key --load`` before launch:

- Signing, which is mandatory. ``commit.gpgsign`` must be true, and git config
  ``agent.signingKey`` must hold a 1Password reference (``op://...``) to an SSH
  private key whose public key is in ``gpg.ssh.allowedSignersFile`` for the
  repository's ``user.email``. With several 1Password accounts, git config
  ``agent.signingAccount`` holds the ID of the one holding the key, as
  ``op read --account`` takes it; without it, ``op`` reads from its default
  account. The key is loaded into a private ssh-agent for ``KEY_HOURS``; agents
  sign through ``ssh-keygen``, and the key is never written to disk. Reading it
  asks the user through 1Password, so a launch requires a loaded key with
  ``KEY_MIN_HOURS`` left and never reads it from 1Password.
- Pushing. Agents reach GitHub over HTTPS through ``gh auth git-credential``, and so
  do the launcher's own fetches and pushes, so none reaches the user's SSH agent.
- Sleep. On macOS, ``caffeinate -i`` keeps the machine awake for ``KEY_HOURS``.

Each launch records its caffeinate process and ssh-agent socket in
``STATE_DIR/RUNS_FILE`` so that ``clean`` can stop them.

``key`` prints when the loaded key expires and until when launches reuse it, and
exits 1 when no key is loaded. ``key --load`` reuses the loaded key while it has
``KEY_MIN_HOURS`` left, as a launch does, and otherwise reads it from 1Password and
restarts its ``KEY_HOURS``; ``key --load --refresh`` reads it from 1Password even
when the loaded one could be reused; ``key --unload`` removes it. ``env`` prints
shell ``export`` lines that make git sign with the loaded key and reach GitHub over
HTTPS, for the supervising session's own commits, fetches and pushes. ``exec --
COMMAND [ARGS...]`` runs ``COMMAND`` in the current directory with exactly the
environment additions ``env`` prints, without ``eval``, and exits with its exit
code. ``env`` and ``exec`` never ask 1Password: they fail when no key is loaded.

Every check fails hard: an issue that fails one is not launched.

``record`` stores, for each branch of the agent's group, the PR number and the
current published commit, but only when the PR's head on GitHub equals the
local branch and GitHub shows every commit of the PR as verified; otherwise it exits
nonzero. The default branch's ruleset does not cover PR branches, so this is the
check that catches an unverified commit before maintainer review. A ``gh`` call that
fails transiently (a rate limit, secondary ones included, an HTTP 5xx, a timeout or a
dropped connection) is retried like a failed ``status --wait`` poll: a one-line
warning on stderr per failure, each pause twice the last from ``WAIT_INTERVAL`` up to
``FAILED_POLL_MAX_PAUSE``, and exit nonzero once calls have failed in a row for
``FAILED_POLL_LIMIT`` seconds. Any other failure, such as an auth error, ends it at
once. It holds no lock while it waits.

``clean`` removes a merged group's worktree through Orca, which stops its terminals
and its agent, deletes its local and ``origin`` branches, and drops it from the
state. A branch is deleted only when the recorded and merged heads agree.
Unconfirmed merges, uncertain ownership, uncommitted changes or other participants
keep the group. Once no group of the
repository is left, it stops the recorded caffeinate processes, and the signing
ssh-agent once its key has expired and no other repository's run records it: until
then, later launches reuse the key. It then reports, as leftovers, issue worktrees
and merged issue branches that no group accounts for, and exits nonzero while
anything is kept or left over.

``status`` classifies each recorded group as ``working``, ``needs-you`` (Orca reports
the agent ``blocked`` or ``waiting``, or reports it ``done`` and its last closing
line says "This needs you", even when everything is recorded), ``done`` (Orca reports
it ``done`` and every PR is open or merged at its recorded commit), ``stopped``
(any other agent state, or work unrecorded) or ``gone`` (no confirmed worker in
the group's worktree). A closing line is a line of the agent's
messages among its last ``READ_ENTRIES`` transcript entries that starts with
"Nothing here needs you" or "This needs you" (indentation, bullets and markdown
emphasis ignored); the agent writes it first in its final message, and the last one
decides. Prompts quote both sentences mid-line, and an earlier turn's closing line is
outdated once a later one exists, so neither counts. ``status --wait`` reports a
newly published pull request or complete stack, including drafts, even while its
agent works, so agent review can start alongside CI. It reports each set of heads
once, independently of the agent's next idle state. Both kinds of news exit 0.
A group is reported
``done`` only after it has stayed done for ``DONE_SETTLE`` seconds: omp's final
reviewer posts its concern 20 to 100 s after an agent finishes and that starts one
more turn, which must not find the group merged and cleaned. Until then a report
lists it as ``settling``, and the next one reports it. A group that resumes working
meanwhile is not reported as done; the other idle states are reported at once. ``--wait``
prints one line on stderr per healthy poll (the time and every group's state), so
that a watcher with nothing to report is visibly alive. It exits 2 after
``--timeout`` hours (a half hour by default, for a progress update), and 3 when
two polls, the second ``IDLE_RECHECK`` seconds after the first,
find nothing working, nothing settling and nothing new (the pause covers a watcher
started just after messaging an agent). A poll that fails (``gh`` or Orca erroring,
or hanging for ``COMMAND_TIMEOUT`` seconds) is reported on stderr and retried, each
pause twice the last up to ``FAILED_POLL_MAX_PAUSE`` (never shorter than the
interval) and each failure restarting the settle period; once polls have failed in a
row for ``FAILED_POLL_LIMIT`` seconds it exits 1 with the last error.
``status --ack`` acknowledges the current state without waiting.

``launch`` of an ``omp`` agent adds ``--config <file>`` for git config
``agent.ompConfig`` (an omp config overlay) unless the agent arguments have one.
Agents sign through git config ``agent.sshProgram`` when it is set, a program that
takes ``ssh-keygen``'s arguments (such as a wrapper adding a policy), and through
``ssh-keygen`` otherwise. Git config ``agent.readPaths`` (absolute paths, newline- or
comma-separated, or repeated) lists reference material outside the worktree, such as
gitignored documentation in the main checkout; ``launch`` appends it to each prompt
as read-only locations, and refuses a path that is relative or missing.

Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
from collections.abc import Generator, Sequence
from pathlib import Path
from string import Template
from typing import Any, NamedTuple

USAGE = "Run one coding agent per group of GitHub issues, each group as a stack."
SCRIPT = Path(__file__).resolve()
PROMPT_TEMPLATE = SCRIPT.parent.parent / "assets" / "prompt.md"
STATE_FILE = "parallel-issues.json"
RUNS_FILE = "parallel-issues-runs.json"
# Branch names the launcher creates (see branch_prefix and slugify).
ISSUE_BRANCH = re.compile(r"[a-z]+/issue-\d+-[a-z0-9-]*")
# Orca exports ORCA_CLI_COMMAND in sessions where `orca` is not the executable to use.
ORCA = os.environ.get("ORCA_CLI_COMMAND") or "orca"
REQUIRED_TOOLS = ("git", "gh")
# Default flags per agent command; `launch -- ARGS` replaces them.
DEFAULT_AGENT_ARGS = {"omp": ["--advisor"]}
# Branches follow the git-branch skill: <type>/issue-<N>-<slug>, where <type> is the
# Conventional Commits type of the change. An issue's labels are the only type signal
# the launcher has. They are matched most specific first, so the result never depends
# on the order GitHub lists them in: a label named after a commit type, then a label
# that stands for one type, then GitHub's generic defaults.
COMMIT_TYPES = (
    "feat",
    "fix",
    "docs",
    "test",
    "refactor",
    "perf",
    "build",
    "ci",
    "chore",
)
LABEL_PREFIXES = (
    *((commit_type, commit_type) for commit_type in COMMIT_TYPES),
    ("tests", "test"),
    ("performance", "perf"),
    ("documentation", "docs"),
    ("bug", "fix"),
    ("enhancement", "feat"),
    ("feature", "feat"),
)
DEFAULT_PREFIX = "fix"
SLUG_WORDS = 4
STOPWORDS = frozenset(
    {"a", "an", "and", "at", "by", "for", "from", "in", "is", "it", "of", "on"}
    | {"or", "so", "the", "to", "when", "with"}
)
AGENT_NAME_MAX = 32  # keeps state keys and terminal titles short
# A new terminal runs the shell's startup files, then the agent; the agent shows as
# working once its first turn starts.
AGENT_START_SECONDS = 90.0
AGENT_START_PAUSE = 2.0
PROMPT_FILE = "parallel-issues-prompt.md"
ORCA_LIST_LIMIT = "10000"
MAX_ITEMS = 100  # issue comments and edits fetched in one query
SIGNING_KEY_SETTING = "agent.signingKey"
SIGNING_ACCOUNT_SETTING = "agent.signingAccount"
KEY_HOURS = 24
# A launch reuses the loaded key only while it has this long left, so that the
# agents it starts can still sign at the end of a long session.
KEY_MIN_HOURS = 8
# Git config that sends GitHub traffic over HTTPS through `gh`. The user's SSH agent
# may ask for approval, which an unattended run cannot give.
GITHUB_OVER_HTTPS = (
    ("url.https://github.com/.insteadOf", "git@github.com:"),
    ("url.https://github.com/.insteadOf", "ssh://git@github.com/"),
    # The empty value drops inherited helpers before adding gh's.
    ("credential.https://github.com.helper", ""),
    ("credential.https://github.com.helper", "!gh auth git-credential"),
)
# Seconds between polls of `status --wait`. A poll is one `gh pr list` per recorded
# branch, one `orca agent list`, and one `orca agent read` per agent that is not
# working, so the supervising session learns that an agent finished within this many
# seconds. At 30 branches that is 3,600 GitHub API calls an hour, within the 5,000
# allowed.
WAIT_INTERVAL = 30.0
WAIT_TIMEOUT_HOURS = 0.5
EXIT_TIMEOUT = 2
EXIT_NOTHING_TO_WAIT = 3
EXIT_POLL_FAILED = 1
# A gh, git or orca call that hangs (a TLS handshake that never completes, say) fails
# after this long, so a watcher retries it instead of blocking forever unseen. Commands
# that wait for the user (1Password) or transfer an unknown amount (git over the
# network) opt out.
COMMAND_TIMEOUT = 120.0
# GitHub outages and rate limits (secondary limits included) usually clear within
# minutes; a watcher or `record` that gives up sooner needs a restart by hand.
FAILED_POLL_LIMIT = 30 * 60.0  # seconds of failing polls or gh calls before giving up
FAILED_POLL_MAX_PAUSE = 300.0  # longest pause between failing polls or gh calls
# omp's final reviewer (`--advisor`) posts its concern 20-100 s after an agent
# finishes, and a concern starts one continuation turn. A group must stay done this
# long before `status --wait` reports it, so that turn can start first.
DONE_SETTLE = 120.0
IDLE_RECHECK = 30.0  # seconds before exit 3 is confirmed
# What `gh` prints when GitHub, not the request, is at fault. Matched against the
# failed command's own output only, never its command line.
TRANSIENT_GH_ERROR = re.compile(
    r"rate limit|abuse detection|HTTP 5\d\d|bad gateway|service unavailable"
    r"|time-?out|timed out|\bTLS\b|connection (?:reset|refused)|\bEOF\b"
    r"|server closed idle connection|broken pipe|network is unreachable"
    r"|no such host|could not resolve host|error connecting|temporary failure",
    re.IGNORECASE,
)
READ_ENTRIES = "20"  # newest transcript entries searched for the closing line
NEEDS_YOU = "This needs you"
ALL_CLEAR = "Nothing here needs you"
# The agent's closing line (assets/prompt.md): a line that starts with one of the two
# sentences, whatever indentation, bullet or markdown emphasis the agent puts before
# it. Prompts quote both mid-line ("End with 'Nothing here needs you' or 'This needs
# you: ...'"), so a match anywhere in a line is not the agent's answer.
CLOSING_LINE = re.compile(rf"^[\s>*_`#•-]*({NEEDS_YOU}|{ALL_CLEAR})\b")
# Orca's agent states are working, blocked, waiting and done; blocked and waiting
# both mean the agent waits for a person. Any other state is never treated as
# finished.
FINISHED_STATUS = "done"
BLOCKED_STATUSES = {"blocked", "waiting"}
HEAD_MOVED = "PR head moved since record"
OMP_CONFIG_SETTING = "agent.ompConfig"
READ_PATHS_SETTING = "agent.readPaths"
SSH_PROGRAM_SETTING = "agent.sshProgram"
STATE_DIR = (
    Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / "agent"
)
ISSUE_QUERY = """
query($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) {
    issue(number: $number) {
      title state body
      author { login }
      labels(first: 20) { nodes { name } }
      userContentEdits(first: 100) { totalCount nodes { editor { login } } }
      comments(first: 100) { totalCount nodes { author { login } body } }
    }
  }
}
"""


class StepError(Exception):
    """A check or command failed; for one group, the other groups still run."""


class CommandError(StepError):
    """A command exited nonzero; ``detail`` is what it printed."""

    def __init__(self, message: str, detail: str) -> None:
        super().__init__(message)
        self.detail = detail


def run(
    args: list[str],
    *,
    cwd: str | None = None,
    env: dict[str, str] | None = None,
    stdin: str | None = None,
    timeout: float | None = COMMAND_TIMEOUT,
) -> str:
    try:
        result = subprocess.run(
            args,
            cwd=cwd,
            env=env,
            input=stdin,
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        # "timed out" matches TRANSIENT_GH_ERROR, so gh_run retries it like an outage.
        detail = f"timed out after {timeout:g} s"
        raise CommandError(f"`{' '.join(args[:4])}` {detail}", detail) from None
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise CommandError(
            f"`{' '.join(args[:4])}` exited {result.returncode}: {detail}", detail
        )
    return result.stdout


def run_json(args: list[str], *, cwd: str | None = None) -> Any:
    return json.loads(run(args, cwd=cwd))


def retry_pause(interval: float, failures: int) -> float:
    """Pause after ``failures`` failures in a row: doubling from ``interval`` up to
    ``FAILED_POLL_MAX_PAUSE``, and never shorter than ``interval``, the pause of a
    healthy poll.
    """
    return min(interval * 2 ** (failures - 1), max(interval, FAILED_POLL_MAX_PAUSE))


def warn_failure(what: str, failures: int, failing_for: float, exc: Exception) -> None:
    """One line on stderr for a failure that will be retried."""
    print(
        f"warning: {what} failed ({failures} in a row, "
        f"{failing_for // 60:.0f} of {FAILED_POLL_LIMIT / 60:.0f} min): "
        f"{' '.join(str(exc).split())}",
        file=sys.stderr,
    )


def gh_run(args: list[str]) -> str:
    """Run ``gh``, retrying transient failures as ``status --wait`` retries polls.

    Other failures, and transient ones lasting ``FAILED_POLL_LIMIT`` seconds, raise.
    """
    failures = 0
    failing_since = 0.0
    while True:
        try:
            return run(["gh", *args])
        except CommandError as exc:
            if not TRANSIENT_GH_ERROR.search(exc.detail):
                raise
            if not failures:
                failing_since = time.monotonic()
            failures += 1
            failing_for = time.monotonic() - failing_since
            if failing_for >= FAILED_POLL_LIMIT:
                raise StepError(
                    f"{exc} (still failing after {failing_for / 60:.0f} min)"
                ) from exc
            warn_failure("gh call", failures, failing_for, exc)
            time.sleep(retry_pause(WAIT_INTERVAL, failures))


def gh_json(args: list[str]) -> Any:
    return json.loads(gh_run(args))


def git_config(key: str, *, cwd: str | None = None) -> str | None:
    result = subprocess.run(
        ["git", "config", "--get", key],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() or None


def orca(*args: str, timeout: float | None = COMMAND_TIMEOUT) -> dict[str, Any]:
    """Run an ``orca`` command with ``--json`` and return its ``result``."""
    try:
        return json.loads(run([ORCA, *args, "--json"], timeout=timeout))["result"]
    except CommandError as exc:
        try:
            error = json.loads(exc.detail)["error"]
        except (ValueError, KeyError, TypeError):
            raise exc from None
        raise StepError(
            f"`orca {' '.join(args[:2])}` failed: {error.get('code')}:"
            f" {error.get('message')}"
        ) from exc


def main_checkout() -> str:
    """The repository's main checkout, the path Orca knows the project by."""
    listed = run(["git", "worktree", "list", "--porcelain"]).splitlines()
    return listed[0].removeprefix("worktree ")


def agent_rows() -> list[dict[str, Any]]:
    """Every agent Orca lists on this machine."""
    listed = orca("agent", "list")
    if listed.get("truncated"):
        raise StepError("`orca agent list` was truncated; an agent may be missing")
    return listed["agents"]


def group_agent(
    entry: dict[str, Any], rows: list[dict[str, Any]]
) -> dict[str, Any] | None:
    """Match the worker observed in the launch terminal, never a later participant."""
    session = entry.get("session")
    if not session:
        return None
    matches = [
        row for row in rows
        if row.get("worktreeId") == entry["worktree_id"]
        and row.get("orcaSessionId") == session
    ]
    return matches[0] if len(matches) == 1 else None


def agent_text(live: dict[str, Any]) -> str:
    """The agent's recent messages, oldest first.

    Orca keeps the start of each message and cuts a long one, which is why the
    closing line is the first line of a final message (assets/prompt.md).
    """
    session = live.get("orcaSessionId")
    if not session:
        return ""
    entries = orca(
        "agent", "read", f"orca_session_id:{session}", "--limit", READ_ENTRIES
    )["entries"]
    return "\n".join(
        entry.get("text") or ""
        for entry in entries
        if entry.get("kind") == "message" and entry.get("role") == "assistant"
    )


def orca_worktrees(top: str) -> dict[str, dict[str, Any]]:
    """Orca's worktrees of the repository at ``top``, by Orca worktree id."""
    listed = orca(
        "worktree", "list", "--repo", f"path:{top}", "--limit", ORCA_LIST_LIMIT
    )
    if listed.get("truncated"):
        raise StepError("`orca worktree list` was truncated")
    return {worktree["id"]: worktree for worktree in listed["worktrees"]}


def terminal_command(command: str, agent_args: list[str], prompt_file: Path) -> str:
    """The shell line typed into a group's terminal.

    The terminal's own shell starts the agent, because Orca's shell integration
    wraps agent commands: for omp it adds the extension that reports the agent's
    state. The assignment fails the line when ``env`` fails, so an agent never
    starts without the signing environment.
    """
    env = shlex.join(["python3", str(SCRIPT), "env"])
    agent = shlex.join([command, *agent_args])
    prompt = shlex.quote(str(prompt_file))
    return (
        f'parallel_issues_env="$({env})" && eval "$parallel_issues_env"'
        f' && {agent} "$(cat {prompt})"'
    )


def await_working(worktree_id: str, agent: str, handle: str) -> str:
    """Wait until Orca lists a working agent in the new worktree.

    That proves the prompt started a turn. Waiting for the turn to end would
    block for hours.
    """
    deadline = time.monotonic() + AGENT_START_SECONDS
    while True:
        listed = orca(
            "agent", "list", "--worktree", f"id:{worktree_id}", "--state", "working"
        )
        for row in listed["agents"]:
            if row.get("terminalHandle") == handle and row.get("orcaSessionId"):
                return row["orcaSessionId"]
        if time.monotonic() >= deadline:
            raise StepError(
                f"{agent} did not start working within {AGENT_START_SECONDS:g} s;"
                " check its terminal in Orca"
            )
        time.sleep(AGENT_START_PAUSE)


def common_dir() -> str:
    return run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"]
    ).strip()


@contextlib.contextmanager
def locked_json(path: Path) -> Generator[dict[str, Any], None, None]:
    """Yield the JSON object in ``path`` under an exclusive lock, then save it.

    Several agents may run ``record`` at once, so every change is a locked
    read-modify-write of the whole file.
    """
    with open(path.with_suffix(".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        entries = json.loads(path.read_text()) if path.exists() else {}
        yield entries
        pending = path.with_suffix(".tmp")
        pending.write_text(json.dumps(entries, indent=2, sort_keys=True) + "\n")
        pending.replace(path)


def state() -> contextlib.AbstractContextManager[dict[str, dict[str, Any]]]:
    """The recorded groups of this repository, keyed by agent name."""
    return locked_json(Path(common_dir()) / STATE_FILE)


def runs() -> contextlib.AbstractContextManager[dict[str, dict[str, Any]]]:
    """What each repository's launches left running, keyed by git common dir.

    ``caffeinate`` holds the process ids that keep the Mac awake and ``sockets`` the
    ssh-agent sockets holding the signing key. Agents of every repository share one
    ssh-agent per key, so this lives outside any one repository.
    """
    STATE_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
    return locked_json(STATE_DIR / RUNS_FILE)


def slugify(title: str) -> str:
    words = [w for w in re.findall(r"[a-z0-9]+", title.lower()) if w not in STOPWORDS]
    return "-".join(words[:SLUG_WORDS])


def agent_name(repo: str, number: int) -> str:
    suffix = f"-{number}"
    stem = re.sub(r"[^a-z0-9_-]+", "-", repo.lower()).strip("-_")
    if not stem[:1].isalpha():
        stem = f"r{stem}"
    return stem[: AGENT_NAME_MAX - len(suffix)].rstrip("-_") + suffix


def branch_prefix(labels: list[str]) -> str:
    names = {label.lower() for label in labels}
    return next(
        (prefix for label, prefix in LABEL_PREFIXES if label in names), DEFAULT_PREFIX
    )


def parse_groups(values: list[str]) -> list[list[int]]:
    groups, seen = [], set()
    for value in values:
        try:
            group = [int(part) for part in value.split(",")]
        except ValueError:
            raise StepError(
                f"bad group {value!r}: use issue numbers like 14,27"
            ) from None
        if len(set(group)) != len(group) or seen.intersection(group):
            raise StepError(f"issue listed twice in {' '.join(values)}")
        seen.update(group)
        groups.append(group)
    return groups


def fetch_issue(owner: str, name: str, number: int, me: str) -> dict[str, Any]:
    """Return the issue if it is safe to hand to an unattended agent."""
    data = run_json(
        ["gh", "api", "graphql", "-f", f"query={ISSUE_QUERY}"]
        + ["-F", f"owner={owner}", "-F", f"name={name}", "-F", f"number={number}"]
    )
    issue = data["data"]["repository"]["issue"]
    if issue is None:
        raise StepError(f"#{number} is not an issue")
    if issue["state"] != "OPEN":
        raise StepError(f"#{number} is {issue['state'].lower()}")
    author = (issue["author"] or {}).get("login")
    if author != me:
        raise StepError(f"#{number} was opened by {author}, not {me}")
    edits = issue["userContentEdits"]
    editors = {(e["editor"] or {}).get("login") for e in edits["nodes"]}
    if edits["totalCount"] > MAX_ITEMS or editors - {me}:
        raise StepError(f"#{number} was edited by someone other than {me}")
    comments = issue["comments"]
    if comments["totalCount"] > MAX_ITEMS:
        raise StepError(f"#{number} has over {MAX_ITEMS} comments; work on it by hand")
    issue["own_comments"] = [
        c["body"] for c in comments["nodes"] if (c["author"] or {}).get("login") == me
    ]
    return issue


def existing_branches(number: int) -> list[str]:
    patterns = [
        f"refs/heads/*/issue-{number}-*",
        f"refs/remotes/origin/*/issue-{number}-*",
    ]
    return run(["git", "for-each-ref", "--format=%(refname:short)", *patterns]).split()


def issue_block(number: int, branch: str, issue: dict[str, Any]) -> str:
    lines = [
        f"### #{number}: {issue['title']}",
        "",
        f"Branch: `{branch}`",
        "",
        "Issue text:",
        "",
        issue["body"].strip() or "(empty)",
    ]
    for index, body in enumerate(issue["own_comments"], 1):
        lines += ["", f"Comment {index} by the issue's author:", "", body.strip()]
    return "\n".join(lines)


def allowed_blobs(path: str, email: str) -> set[str]:
    """Key blobs that ``path`` (an allowed_signers file) allows for ``email``."""
    blobs = set()
    for line in Path(path).expanduser().read_text().splitlines():
        fields = line.split()
        if not fields or fields[0].startswith("#"):
            continue
        if email in fields[0].split(","):
            # principals [options] keytype blob [comment]
            for i, field in enumerate(fields[1:-1], 1):
                if field.startswith(("ssh-", "ecdsa-", "sk-")):
                    blobs.add(fields[i + 1])
                    break
    return blobs


class KeySource(NamedTuple):
    """Where the agent key is in 1Password: a secret reference, and the account to
    read it from, or None for ``op``'s default account.
    """

    reference: str
    account: str | None


def signing_settings() -> tuple[str, KeySource, str]:
    """The repository's ``user.email``, agent key source and allowed signers."""
    email = git_config("user.email")
    if not email:
        raise StepError("no user.email for this repository; check your git config")
    # Every agent commit must be signed and verify on GitHub, so there is no
    # unsigned mode: a missing piece stops the launch.
    reference = git_config(SIGNING_KEY_SETTING)
    allowed_signers = git_config("gpg.ssh.allowedSignersFile")
    if git_config("commit.gpgsign") != "true" or not reference or not allowed_signers:
        raise StepError(
            f"agents sign every commit: set commit.gpgsign=true, {SIGNING_KEY_SETTING}"
            " and gpg.ssh.allowedSignersFile for this repository"
        )
    source = KeySource(reference, git_config(SIGNING_ACCOUNT_SETTING))
    return email, source, allowed_signers


def key_socket(source: KeySource) -> Path:
    """The ssh-agent socket for ``source``: one agent per key, so loading one
    scope's key never disturbs agents signing with another.
    """
    # The same reference can name different keys in different accounts.
    name = (
        f"{source.account}\n{source.reference}" if source.account else source.reference
    )
    digest = hashlib.sha256(name.encode()).hexdigest()[:12]
    return STATE_DIR / f"ssh-agent-{digest}.sock"


def expiry_file(socket: Path) -> Path:
    """Where the time the key in ``socket``'s agent expires is kept (epoch seconds)."""
    return socket.with_suffix(".expires")


def key_expires(socket: Path) -> float | None:
    """When the key in the ssh-agent at ``socket`` expires.

    None when the agent holds no key, or its expiry time is past or was not recorded
    (a launch made before the launcher recorded it).
    """
    env = {**os.environ, "SSH_AUTH_SOCK": str(socket)}
    probe = subprocess.run(["ssh-add", "-l"], env=env, capture_output=True, check=False)
    if probe.returncode != 0:  # 1: running but empty, 2: no agent
        return None
    try:
        expires = float(expiry_file(socket).read_text())
    except (OSError, ValueError):
        return None
    return expires if expires > time.time() else None


def loaded_key(
    source: KeySource, email: str, allowed_signers: str
) -> tuple[str, Path, float] | None:
    """The public key, socket and expiry time of ``source``'s loaded key.

    None when no live key is loaded, or the agent holds anything but one key that
    ``allowed_signers`` allows for ``email``.
    """
    socket = key_socket(source)
    expires = key_expires(socket)
    if expires is None:
        return None
    env = {**os.environ, "SSH_AUTH_SOCK": str(socket)}
    loaded = run(["ssh-add", "-L"], env=env).splitlines()
    if len(loaded) != 1:
        return None
    if loaded[0].split()[1] not in allowed_blobs(allowed_signers, email):
        return None
    return loaded[0], socket, expires


def load_signing_key(
    source: KeySource, email: str, allowed_signers: str
) -> tuple[str, Path, float]:
    """Read the key behind ``source`` from 1Password into its own ssh-agent.

    Return the public key, the agent socket and the time the key expires. Reading
    asks the user through 1Password, and fails once that prompt times out.
    """
    STATE_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
    STATE_DIR.chmod(0o700)
    socket = key_socket(source)
    env = {**os.environ, "SSH_AUTH_SOCK": str(socket)}
    probe = subprocess.run(["ssh-add", "-l"], env=env, capture_output=True, check=False)
    if probe.returncode == 2:  # 0: keys loaded, 1: running but empty, 2: no agent
        socket.unlink(missing_ok=True)
        run(["ssh-agent", "-a", str(socket)])
    # Read through the 1Password app, which can reach personal vaults, rather than
    # a service account the shell may export for other tools.
    app_env = {k: v for k, v in os.environ.items() if k != "OP_SERVICE_ACCOUNT_TOKEN"}
    # KLUDGE: on macOS 27.2 the system blocks op from reading the 1Password app's
    # settings.json in its Group Container, so op reports "No accounts configured"
    # or "not signed in" even with Settings > Developer > Integrate with 1Password
    # CLI on. This variable, undocumented by 1Password, makes op use the app
    # integration without that file. It is set here as well as in ~/.zshenv, because
    # a shell started before that file had it would otherwise fail. Remove it once
    # `env -u OP_BIOMETRIC_UNLOCK_ENABLED op account list` lists the accounts again.
    app_env.setdefault("OP_BIOMETRIC_UNLOCK_ENABLED", "true")
    account = ["--account", source.account] if source.account else []
    read = ["op", "read", *account, source.reference]
    key = run(read, env=app_env, timeout=None)  # waits on the user
    if "PRIVATE KEY" not in key:
        raise StepError(f"{SIGNING_KEY_SETTING} does not point at an SSH private key")
    # Taken before loading, so the recorded time never outlasts the key. Re-adding a
    # loaded key restarts its lifetime.
    expires = time.time() + KEY_HOURS * 3600
    run(["ssh-add", "-q", "-t", f"{KEY_HOURS}h", "-"], env=env, stdin=key)
    loaded = run(["ssh-add", "-L"], env=env).splitlines()
    if len(loaded) != 1:
        raise StepError(f"{socket} holds {len(loaded)} keys; expected 1")
    public = loaded[0]
    if public.split()[1] not in allowed_blobs(allowed_signers, email):
        run(["ssh-add", "-D"], env=env)  # this agent holds only this key
        expiry_file(socket).unlink(missing_ok=True)
        raise StepError(
            f"the agent key is not in {allowed_signers} for {email}, so its"
            " signatures would not verify"
        )
    expiry_file(socket).write_text(f"{expires:.0f}\n")
    return public, socket, expires


def key_lifetime(expires: float) -> str:
    """When a key expiring at ``expires`` expires, and until when launches reuse it."""
    left = (expires - time.time()) / 3600
    when = time.strftime("%Y-%m-%d %H:%M", time.localtime(expires))
    until = time.strftime(
        "%Y-%m-%d %H:%M", time.localtime(expires - KEY_MIN_HOURS * 3600)
    )
    return f"expires {when} ({left:.1f} h left); launches reuse it until {until}"


def launch_key(
    source: KeySource, email: str, allowed_signers: str, refresh: bool = False
) -> tuple[str, Path]:
    """The key for ``key --load``: the loaded one while it has
    ``KEY_MIN_HOURS`` left, otherwise one read from 1Password, which asks the user.
    ``refresh`` reads it from 1Password even when a loaded one could be reused.
    """
    current = None if refresh else loaded_key(source, email, allowed_signers)
    if current and current[2] - time.time() >= KEY_MIN_HOURS * 3600:
        public, socket, expires = current
        print(f"signing key: reused; it {key_lifetime(expires)}")
    else:
        public, socket, expires = load_signing_key(source, email, allowed_signers)
        print(f"signing key: read from 1Password; it {key_lifetime(expires)}")
    return public, socket


def record_run(socket: Path, awake: int | None) -> None:
    """Record what a launch or ``key --load`` left running, so ``clean`` stops it."""
    with runs() as recorded:
        mine = recorded.setdefault(common_dir(), {"caffeinate": [], "sockets": []})
        if awake:
            mine["caffeinate"].append(awake)
        if str(socket) not in mine["sockets"]:
            mine["sockets"].append(str(socket))


def config_env(config: Sequence[tuple[str, str]]) -> dict[str, str]:
    """Environment that adds ``config`` to every git command."""
    env = {"GIT_CONFIG_COUNT": str(len(config))}
    for index, (key, value) in enumerate(config):
        env[f"GIT_CONFIG_KEY_{index}"] = key
        env[f"GIT_CONFIG_VALUE_{index}"] = value
    return env


def github_git(args: list[str]) -> str:
    """Run a git command that reaches GitHub, over HTTPS (``GITHUB_OVER_HTTPS``)."""
    return run(args, env={**os.environ, **config_env(GITHUB_OVER_HTTPS)}, timeout=None)


def check_origin(repo: str) -> None:
    """Do not inspect one repository and write to another."""
    fetch_url = github_git(["git", "remote", "get-url", "origin"]).strip()
    push_urls = github_git(
        ["git", "remote", "get-url", "--push", "--all", "origin"]
    ).splitlines()
    destination = fetch_url.removesuffix(".git").lower()
    if push_urls != [fetch_url] or destination != f"https://github.com/{repo.lower()}":
        raise StepError("cannot confirm origin fetch and push destinations")


def agent_env(public: str, socket: Path) -> dict[str, str]:
    """Environment that lets an agent sign and push without prompting."""
    config = [
        *GITHUB_OVER_HTTPS,
        ("gpg.format", "ssh"),
        ("gpg.ssh.program", git_config(SSH_PROGRAM_SETTING) or "ssh-keygen"),
        ("user.signingkey", f"key::{public}"),
        ("commit.gpgsign", "true"),
    ]
    return {"SSH_AUTH_SOCK": str(socket), **config_env(config)}


def read_paths() -> list[str]:
    """Absolute paths from git config ``agent.readPaths`` (newline- or comma-separated)
    that agents may read but never write: reference material outside the worktree.
    """
    result = subprocess.run(
        ["git", "config", "--get-all", READ_PATHS_SETTING],
        capture_output=True,
        text=True,
        check=False,
    )
    paths = [
        path.strip()
        for value in result.stdout.splitlines()
        for path in value.split(",")
        if path.strip()
    ]
    for path in paths:
        if not Path(path).is_absolute():
            raise StepError(f"{READ_PATHS_SETTING} has {path}, which is not absolute")
        if not Path(path).exists():
            raise StepError(f"{READ_PATHS_SETTING} has {path}, which does not exist")
    return paths


def reference_section(paths: list[str]) -> str:
    """The prompt section that lists ``paths`` as read-only reference locations."""
    if not paths:
        return ""
    listed = "\n".join(f"- {path}" for path in paths)
    return (
        "\n## Reference Material\n\n"
        "These locations are outside this worktree. Read them when the repository's"
        " instructions point you at them; never write, edit or delete anything there.\n\n"
        f"{listed}\n"
    )


def keep_awake() -> int | None:
    """Keep the Mac awake for ``KEY_HOURS``; return the process to stop afterwards."""
    if not shutil.which("caffeinate"):
        return None
    return subprocess.Popen(
        ["caffeinate", "-i", "-t", str(KEY_HOURS * 3600)],
        start_new_session=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ).pid


def with_omp_config(command: str, agent_args: list[str]) -> list[str]:
    """Add the omp config overlay named by ``agent.ompConfig`` to ``agent_args``."""
    setting = git_config(OMP_CONFIG_SETTING) if command == "omp" else None
    if not setting or any(
        arg == "--config" or arg.startswith("--config=") for arg in agent_args
    ):
        return agent_args
    path = Path(setting).expanduser().resolve()
    if not path.is_file():
        raise StepError(f"{OMP_CONFIG_SETTING} is {setting}, which is not a file")
    return [*agent_args, "--config", str(path)]


def launch(
    values: list[str], command: str, agent_args: list[str], dry_run: bool
) -> int:
    if shutil.which(command) is None:
        raise StepError(f"agent command {command} is not on PATH")
    groups = parse_groups(values)
    agent_args = with_omp_config(command, agent_args)
    if dry_run:
        print(f"agent command: {command} {shlex.join(agent_args)}")
    template = Template(PROMPT_TEMPLATE.read_text())
    references = read_paths()
    repo = run_json(
        ["gh", "repo", "view", "--json", "owner,name,nameWithOwner,defaultBranchRef"]
    )
    owner, name = repo["owner"]["login"], repo["name"]
    base = f"origin/{repo['defaultBranchRef']['name']}"
    me = run(["gh", "api", "user", "--jq", ".login"]).strip()
    top = main_checkout()
    check_origin(repo["nameWithOwner"])
    github_git(["git", "fetch", "--quiet", "--no-write-fetch-head", "origin"])
    base_oid = ref_head(f"refs/remotes/{base}")
    if not base_oid or base_oid != remote_head(repo["defaultBranchRef"]["name"]):
        raise StepError(f"cannot confirm the current tip of {base}")

    email, source, allowed_signers = signing_settings()
    if not dry_run:
        try:
            orca("repo", "show", "--repo", f"path:{top}")
        except StepError as exc:
            raise StepError(
                f"{top} is not an Orca project ({exc}); add it with"
                f" `orca repo add --path {top}`"
            ) from exc
        current = loaded_key(source, email, allowed_signers)
        if not current:
            raise StepError(NO_KEY)
        _, socket, expires = current
        if expires - time.time() < KEY_MIN_HOURS * 3600:
            raise StepError("signing key expires too soon; run `key --load` with the user")
        # Recorded so that `clean` can stop both once this repository's groups are
        # gone, instead of leaving them to their timeouts.
        record_run(socket, keep_awake())

    failures = 0
    for group in groups:
        label = ",".join(f"#{n}" for n in group)
        try:
            branches, blocks = [], []
            for number in group:
                issue = fetch_issue(owner, name, number, me)
                if taken := existing_branches(number):
                    raise StepError(f"#{number} already has {', '.join(taken)}")
                prefix = branch_prefix([n["name"] for n in issue["labels"]["nodes"]])
                branch = f"{prefix}/issue-{number}-{slugify(issue['title'])}"
                branches.append(branch)
                blocks.append(issue_block(number, branch, issue))
            agent = agent_name(name, group[0])
            with state() as entries:
                if agent in entries:
                    raise StepError(f"{agent} is already recorded; run clean first")
            prompt = template.substitute(
                repo=repo["nameWithOwner"],
                base=f"{base} at {base_oid}",
                trunk=repo["defaultBranchRef"]["name"],
                email=email,
                branches=", ".join(f"`{b}`" for b in branches),
                bottom=branches[0],
                issues="\n\n".join(blocks),
                record=f"python3 {SCRIPT} record",
            ) + reference_section(references)
            if dry_run:
                print(f"{label}: would create {branches[0]} from {base}, agent {agent}")
                print("-" * 72, prompt.rstrip(), "-" * 72, sep="\n")
                continue

            created = orca(
                "worktree",
                "create",
                "--repo",
                f"path:{top}",
                "--name",
                "issue-" + "-".join(str(number) for number in group),
                "--branch",
                branches[0],
                "--base-branch",
                base,
                "--parent-worktree",
                f"path:{top}",
                timeout=None,
            )["worktree"]
            created_branch = (created.get("branch") or "").removeprefix("refs/heads/")
            if created_branch != branches[0]:
                raise StepError(
                    f"Orca created {created.get('branch')} instead of {branches[0]} in"
                    f" {created['path']}; inspect ownership before cleanup"
                )
            path = os.path.realpath(created["path"])
            with state() as entries:
                if agent in entries:
                    raise StepError(f"{agent} already recorded; inspect {path}")
                entries[agent] = {
                    "issues": group,
                    "repo": repo["nameWithOwner"],
                    "branches": branches,
                    "trunk": repo["defaultBranchRef"]["name"],
                    "path": path,
                    "worktree_id": created["id"],
                    "submitted": {},
                }
            # A failure from here on leaves the recorded worktree for inspection.
            if branch_head(branches[0]) != base_oid:
                raise StepError(f"{base} moved during launch; inspect {path}")
            git_dir = run(["git", "rev-parse", "--absolute-git-dir"], cwd=path).strip()
            prompt_file = Path(git_dir) / PROMPT_FILE
            prompt_file.write_text(prompt)
            terminal = orca(
                "terminal",
                "create",
                "--worktree",
                f"id:{created['id']}",
                "--title",
                agent,
                "--command",
                terminal_command(command, agent_args, prompt_file),
            )
            handle = terminal.get("terminal", {}).get("handle")
            if not handle:
                raise StepError(f"unconfirmed launch in {path}; inspect before retrying")
            session = await_working(created["id"], agent, handle)
            with state() as entries:
                entries[agent]["session"] = session
            print(f"{label}: {agent} started on {branches[0]}")
        except StepError as exc:
            failures += 1
            print(f"{label}: FAILED: {exc}", file=sys.stderr)
    return 1 if failures else 0


def ref_head(ref: str) -> str | None:
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", ref],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() or None


def branch_head(branch: str) -> str | None:
    return ref_head(f"refs/heads/{branch}")


def unverified_commits(repo: str, number: int, head: str) -> list[str]:
    """Commits of pull request ``number`` that GitHub does not show as verified.

    GitHub lists at most 250 commits of a pull request, so a longer one cannot be
    checked this way and counts as unverified.
    """
    endpoint = f"repos/{repo}/pulls/{number}"
    lines = gh_run(
        ["api", "--paginate", f"{endpoint}/commits"]
        + [
            "--jq",
            (
                '.[] | "\\(.sha) \\(.commit.verification.verified)'
                ' \\(.commit.verification.reason)"'
            ),
        ]
    ).splitlines()
    pr = gh_json(["api", endpoint])
    total = pr["commits"]
    if pr["state"] != "open" or pr["head"]["sha"] != head:
        return ["PR changed while verifying commits"]
    if not any(line.startswith(head + " ") for line in lines):
        return ["published head missing from verified commits"]
    if len(lines) != total:
        return [f"only {len(lines)} of {total} commits could be checked"]
    return [
        f"{sha} {reason}"
        for sha, verified, reason in (line.split(" ", 2) for line in lines)
        if verified != "true"
    ]


def record() -> int:
    top = os.path.realpath(run(["git", "rev-parse", "--show-toplevel"]).strip())
    # Every GitHub call comes before the state lock: a rate limit can keep a call
    # waiting for minutes, and the lock would stall every other agent's `record` and
    # the watcher meanwhile.
    repo = gh_run(["repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"])
    found = [(a, e) for a, e in recorded_groups().items() if e["path"] == top]
    if len(found) != 1:
        raise StepError(f"{top} does not identify one recorded worktree")
    agent, entry = found[0]
    if repo.strip() != entry.get("repo") or not entry.get("session"):
        raise StepError("cannot confirm the recorded repository and worker")
    check_origin(repo.strip())
    submitted: dict[str, dict[str, Any]] = {}
    problems = 0
    for branch in entry["branches"]:
        head = branch_head(branch)
        previous = entry["submitted"].get(branch)
        prs = gh_json(
            ["pr", "list", "--head", branch, "--state", "open"]
            + ["--json", "number,headRefOid,url,isCrossRepository"]
        )
        prs = [p for p in prs if not p["isCrossRepository"]]
        if previous and not prs:
            prior = gh_json([
                "pr", "view", str(previous["pr"]), "--json", "state,headRefOid",
            ])
            if prior["state"] == "MERGED" and prior["headRefOid"] == previous["oid"]:
                print(f"already merged {branch} PR #{previous['pr']}")
                continue
        if head is None or len(prs) != 1:
            problems += 1
            print(f"not submitted  {branch}: need a local head and one open PR")
            continue
        pr = prs[0]
        if pr["headRefOid"] != head or (previous and previous["pr"] != pr["number"]):
            problems += 1
            print(f"MISMATCH       {branch}: local {head[:7]}, PR {pr['url']}")
            continue
        # Only the default branch's ruleset rejects unsigned pushes, so a
        # pull request branch has to be checked commit by commit.
        if bad := unverified_commits(repo.strip(), pr["number"], head):
            problems += 1
            print(f"UNVERIFIED     {branch} {pr['url']}: {'; '.join(bad)}")
            continue
        submitted[branch] = {"pr": pr["number"], "oid": head}
    with state() as entries:
        current = entries.get(agent)
        if (
            not current
            or current["worktree_id"] != entry["worktree_id"]
            or current.get("session") != entry["session"]
            or current["submitted"] != entry["submitted"]
        ):
            raise StepError("assignment changed during verification; reconcile first")
        for branch, result in submitted.items():
            if branch_head(branch) != result["oid"]:
                raise StepError(f"{branch} changed during verification")
        current["submitted"].update(submitted)
    for branch, result in submitted.items():
        print(f"recorded       {branch} {result['oid'][:7]} PR #{result['pr']}")
    return 1 if problems else 0


def branch_report(branch: str, entry: dict[str, Any]) -> dict[str, Any]:
    """What GitHub shows for ``branch``, against what ``record`` stored for it.

    A moved head is unexplained until reconciled, even after a partial merge.
    """
    recorded = entry["submitted"].get(branch)
    prs = run_json(
        ["gh", "pr", "list", "--head", branch, "--state", "all"]
        + [
            "--json",
            "number,state,url,headRefOid,baseRefName,baseRefOid,isDraft,isCrossRepository",
        ]
    )
    prs = [p for p in prs if not p["isCrossRepository"]]
    wanted = recorded["pr"] if recorded else None
    open_prs = [p for p in prs if p["state"] == "OPEN"]
    if recorded:
        pr = next((p for p in prs if p["number"] == wanted), None)
    else:
        pr = open_prs[0] if len(open_prs) == 1 else None
    submitted, note = False, None
    if len(open_prs) > 1 or (recorded and open_prs and open_prs[0]["number"] != wanted):
        pr = None
        note = "conflicting open PRs; reconcile the branch"
    elif recorded and pr:
        if pr["headRefOid"] != recorded["oid"]:
            note = HEAD_MOVED
        elif pr["state"] == "MERGED":
            submitted = True
        elif pr["state"] == "OPEN":
            submitted = branch_head(branch) == recorded["oid"]
            if not submitted:
                note = "local head changed since record"
    return {
        "branch": branch,
        "recorded": bool(recorded),
        "oid": recorded["oid"] if recorded else None,
        "pr": pr["number"] if pr else None,
        "pr_state": pr["state"] if pr else None,
        "pr_head": pr["headRefOid"] if pr else None,
        "base": pr["baseRefName"] if pr else None,
        "base_oid": pr["baseRefOid"] if pr else None,
        "draft": pr["isDraft"] if pr else None,
        "url": pr["url"] if pr else None,
        "submitted": submitted,
        "note": note,
    }


def published_heads(
    entry: dict[str, Any], branches: list[dict[str, Any]]
) -> list[list[Any]]:
    """Return PRs and commits for agent review, regardless of draft status.

    During a push GitHub can show a mix of old and new layers. Each open layer
    must match its local branch and target the preceding one. After a partial
    merge, the first remaining layer must target the default branch again.
    """
    base = entry.get("trunk")
    heads = []
    for b in branches:
        if not heads and b["pr_state"] == "MERGED" and b["submitted"]:
            continue
        if (
            b["pr_state"] != "OPEN"
            or b["base"] != base
            or (heads and b["base_oid"] != heads[-1][1])
            or b["pr_head"] != branch_head(b["branch"])
        ):
            return []
        heads.append([b["pr"], b["pr_head"]])
        base = b["branch"]
    return heads


def says_needs_you(output: str) -> bool:
    """Whether the last closing line in ``output`` is ``NEEDS_YOU``.

    Only lines that start with a closing sentence count (``CLOSING_LINE``), so a prompt
    quoting them mid-line is ignored, and the last one decides, so an earlier turn's
    closing line does not outlive a later one.
    """
    closing = None
    for line in output.splitlines():
        if match := CLOSING_LINE.match(line):
            closing = match.group(1)
    return closing == NEEDS_YOU


def inspect_group(
    agent: str, entry: dict[str, Any], live: dict[str, Any] | None
) -> dict[str, Any]:
    """Classify one group; ``signature`` identifies its state for acknowledging.

    A working agent is never ``done``, whatever was recorded before it resumed, and
    neither is a blocked or waiting one: Orca reports those states when the agent
    waits for a person, so it needs the user even if its old records are complete.
    Only an agent Orca reports ``done`` can be ``done``, or ``needs-you`` by its
    closing line (``says_needs_you``).
    """
    branches = [branch_report(branch, entry) for branch in entry["branches"]]
    published = published_heads(entry, branches)
    agent_status = live.get("state") if live else None
    if live is None:
        state_name = "gone"
    elif agent_status == "working":
        state_name = "working"
    elif agent_status in BLOCKED_STATUSES or (
        agent_status == FINISHED_STATUS and says_needs_you(agent_text(live))
    ):
        state_name = "needs-you"
    elif (
        agent_status == FINISHED_STATUS
        and all(b["submitted"] for b in branches)
        and (all(b["pr_state"] == "MERGED" for b in branches) or published)
    ):
        state_name = "done"
    else:
        state_name = "stopped"
    signature = {
        "state": state_name,
        "branches": [
            [
                b["branch"], b["oid"], b["pr"], b["pr_state"], b["pr_head"],
                b["base"], b["base_oid"], b["draft"],
            ]
            for b in branches
        ],
    }
    return {
        "state": state_name,
        "path": entry["path"],
        "session": entry.get("session"),
        "branches": branches,
        "published": published,
        "signature": signature,
    }


def recorded_groups() -> dict[str, dict[str, Any]]:
    with state() as entries:
        return dict(entries)


def inspect_groups(groups: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Report on every recorded group, by issue order, from one Orca agent list.

    Orca's agent states are ``working``, ``blocked``, ``waiting`` and ``done``; a
    group whose worktree has no agent is ``gone``.
    """
    rows = agent_rows()
    return {
        agent: inspect_group(agent, entry, group_agent(entry, rows))
        for agent, entry in sorted(groups.items(), key=lambda item: item[1]["issues"])
    }


def render(reports: dict[str, dict[str, Any]], changed: set[str]) -> str:
    lines = []
    for agent, report in reports.items():
        lines.append(
            f"{agent}: {report['state']}{' (changed)' if agent in changed else ''}"
        )
        lines.append(f"  worktree: {report['path']}")
        lines.append(f"  worker session: {report['session'] or 'unconfirmed'}")
        if report["published"]:
            heads = ", ".join(f"#{n} at {oid}" for n, oid in report["published"])
            lines.append(f"  published for review: {heads}")
        for b in report["branches"]:
            pr = "no PR"
            if b["pr"]:
                label = b["pr_state"].lower()
                if label == "open" and b["draft"]:
                    label = "draft"
                pr = f"{label} {b['url']}"
            recorded = "recorded" if b["recorded"] else "not recorded"
            note = f"; {b['note']}" if b["note"] else ""
            lines.append(f"  {b['branch']}: {pr} ({recorded}{note})")
    return "\n".join(lines)


def acknowledge(reports: dict[str, dict[str, Any]]) -> None:
    """Store each group's current signature as the one the reader has seen."""
    with state() as entries:
        for agent, report in reports.items():
            if agent in entries:
                if report["state"] != "working":
                    entries[agent]["acknowledged"] = report["signature"]
                if report["published"]:
                    entries[agent]["reported_heads"] = report["published"]


def poll() -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Return (recorded groups, their reports); forget acknowledgements of workers.

    A group seen working has moved on, so the state it ends in is news even when it
    equals the one that was acknowledged.
    """
    groups = recorded_groups()
    reports = inspect_groups(groups)
    resumed = [
        agent
        for agent, report in reports.items()
        if report["state"] == "working" and "acknowledged" in groups[agent]
    ]
    if resumed:
        with state() as entries:
            for agent in resumed:
                if agent in entries:
                    entries[agent].pop("acknowledged", None)
        for agent in resumed:
            groups[agent].pop("acknowledged", None)
    return groups, reports


def settling(
    groups: dict[str, dict[str, Any]],
    reports: dict[str, dict[str, Any]],
    since: dict[str, tuple[dict[str, Any], float]],
    now: float,
) -> set[str]:
    """The groups that are done, not yet acknowledged, and not for ``DONE_SETTLE`` s.

    ``since`` maps each such group to its signature and when it was first seen so. It
    is updated in place: a group that is anything else, or whose signature changed,
    starts over.
    """
    news = {
        agent: report["signature"]
        for agent, report in reports.items()
        if report["state"] == "done"
        and report["signature"] != groups[agent].get("acknowledged")
    }
    for agent in since.keys() - news.keys():
        del since[agent]
    for agent, signature in news.items():
        if agent not in since or since[agent][0] != signature:
            since[agent] = (signature, now)
    return {agent for agent, (_, first) in since.items() if now - first < DONE_SETTLE}


def log_poll(reports: dict[str, dict[str, Any]]) -> None:
    """One line on stderr per poll: the time and every group's state, so that a
    watcher that polls but has nothing to report is told from one that is stuck.
    """
    states = " ".join(f"{agent}={r['state']}" for agent, r in reports.items())
    line = f"{time.strftime('%H:%M:%S')} poll: {states or 'no groups'}"
    print(line, file=sys.stderr, flush=True)


def wait_for_change(interval: float, hours: float) -> int:
    """Poll for new published heads or an unreported idle state.

    A done group counts only after ``DONE_SETTLE`` seconds of staying done, so omp's
    final reviewer can start a continuation turn first; one that resumes working in
    the meantime is never reported. Exits ``EXIT_NOTHING_TO_WAIT`` once two polls in a
    row, the second ``IDLE_RECHECK`` seconds after the first, find nothing working,
    nothing settling and nothing new: an agent just messaged may not show as working
    yet, and a watcher started again after a finished run must not spin. Polls that
    fail are retried with a growing pause and restart the settle period; once they
    have failed in a row for ``FAILED_POLL_LIMIT`` seconds, the last error ends the
    wait.
    """
    deadline = time.monotonic() + hours * 3600
    idle_polls = failed_polls = 0
    failing_since = 0.0
    since: dict[str, tuple[dict[str, Any], float]] = {}
    while True:
        pause = interval
        try:
            groups, reports = poll()
        except StepError as exc:
            if not failed_polls:
                failing_since = time.monotonic()
            failed_polls += 1
            idle_polls = 0
            since.clear()  # the agent may have resumed and finished unseen
            failing_for = time.monotonic() - failing_since
            warn_failure("poll", failed_polls, failing_for, exc)
            if failing_for >= FAILED_POLL_LIMIT:
                print(f"FAILED: {exc}", file=sys.stderr)
                return EXIT_POLL_FAILED
            pause = retry_pause(interval, failed_polls)
        else:
            failed_polls = 0
            log_poll(reports)
            pending = settling(groups, reports, since, time.monotonic())
            # A group still settling is neither reported nor acknowledged; the
            # report lists it as `settling` so that no group goes missing from it.
            reported = {a: r for a, r in reports.items() if a not in pending}
            changed = {
                agent
                for agent, report in reported.items()
                if (
                    report["published"]
                    and report["published"] != groups[agent].get("reported_heads")
                ) or (
                    report["state"] != "working"
                    and report["signature"] != groups[agent].get("acknowledged")
                )
            }
            if changed:
                shown = {
                    a: {**r, "state": "settling"} if a in pending else r
                    for a, r in reports.items()
                }
                text = render(shown, changed)
                print(text)
                acknowledge(reported)
                return 0
            if pending or any(r["state"] == "working" for r in reports.values()):
                idle_polls = 0
            else:
                idle_polls += 1
                if idle_polls >= 2:
                    print(
                        "Nothing to wait for: no agent is working and nothing is new."
                    )
                    return EXIT_NOTHING_TO_WAIT
                pause = min(interval, IDLE_RECHECK)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            print(f"Timed out after {hours:g} h; nothing new.")
            return EXIT_TIMEOUT
        time.sleep(min(pause, remaining))


def status(ack: bool) -> int:
    groups = recorded_groups()
    if not groups:
        print("No recorded groups.")
        return 0
    reports = inspect_groups(groups)
    print(render(reports, set()))
    if ack:
        acknowledge(reports)
        print(f"Acknowledged {len(reports)} group(s).")
    return 0


def worktree_branches() -> dict[str, str]:
    """Map each worktree path to the branch checked out there."""
    found, path = {}, ""
    for line in run(["git", "worktree", "list", "--porcelain", "-z"]).split("\0"):
        if line.startswith("worktree "):
            path = os.path.realpath(line.removeprefix("worktree "))
            found[path] = "(detached)"
        elif line.startswith("branch refs/heads/"):
            found[path] = line.removeprefix("branch refs/heads/")
    return found


def blockers(agent: str, entry: dict[str, Any], top: str) -> list[str]:
    """Keep the group unless every layer and the workspace are accounted for."""
    repo = entry.get("repo")
    if not repo or not entry.get("session"):
        return ["launch repository or worker session unconfirmed"]
    reasons = []
    for branch in entry["branches"]:
        if branch == entry["trunk"] or not ISSUE_BRANCH.fullmatch(branch):
            reasons.append(f"{branch}: not a delivery branch")
            continue
        submitted = entry["submitted"].get(branch)
        if not submitted:
            reasons.append(f"{branch}: not recorded as submitted")
            continue
        pr = run_json([
            "gh", "pr", "view", str(submitted["pr"]), "--repo", repo, "--json",
            "state,headRefName,headRefOid,isCrossRepository,baseRefName",
        ])
        if (
            pr["state"] != "MERGED" or pr["isCrossRepository"]
            or pr["headRefName"] != branch or pr["headRefOid"] != submitted["oid"]
            or pr["baseRefName"] != entry["trunk"]
        ):
            reasons.append(f"{branch}: cannot confirm merge of PR #{submitted['pr']} into trunk")
            continue
        remote = remote_head(branch)
        if remote is not None:
            for role in ("--head", "--base"):
                open_prs = run_json([
                    "gh", "pr", "list", "--repo", repo, role, branch,
                    "--state", "open", "--json", "number,isCrossRepository",
                ])
                if any(role == "--base" or not pr["isCrossRepository"] for pr in open_prs):
                    reasons.append(f"{branch}: still used by an open pull request")
                    break
        for name, head in ((branch, branch_head(branch)), (f"origin/{branch}", remote)):
            if head and head != submitted["oid"]:
                reasons.append(f"{name} is at {head[:7]}, not the merged head")

    path, workspace_id = entry["path"], entry["worktree_id"]
    worktrees = worktree_branches()
    for other, branch in worktrees.items():
        if other != path and branch in entry["branches"]:
            reasons.append(f"{branch} in use at {other}")
    workspace = orca_worktrees(top).get(workspace_id)
    if entry.get("workspace_removed"):
        if workspace or path in worktrees or os.path.lexists(path):
            reasons.append("worktree reappeared after removal")
        return reasons
    if not workspace or os.path.realpath(workspace["path"]) != path or path not in worktrees:
        reasons.append("cannot confirm the recorded Orca worktree")
    elif worktrees[path] not in entry["branches"]:
        reasons.append(f"worktree has {worktrees[path]} checked out")
    elif run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=path):
        reasons.append("worktree has uncommitted changes")
    if reasons:
        return reasons

    terminals = orca("terminal", "list", "--worktree", f"id:{workspace_id}")
    rows = [row for row in agent_rows() if row.get("worktreeId") == workspace_id]
    live = group_agent(entry, rows)
    if not live or live.get("state") != FINISHED_STATUS or len(rows) != 1:
        reasons.append(f"cannot confirm {agent} is the only participant and finished")
    elif (
        not live.get("terminalHandle") or terminals.get("truncated")
        or [t["handle"] for t in terminals["terminals"]] != [live["terminalHandle"]]
    ):
        reasons.append("cannot confirm exclusive use of the terminal")
    return reasons


def remote_head(branch: str) -> str | None:
    ref = f"refs/heads/{branch}"
    lines = github_git(["git", "ls-remote", "--refs", "origin", ref]).splitlines()
    for line in lines:
        oid, name = line.split("\t")
        if name == ref:
            return oid
    return None


def remove_group(agent: str, entry: dict[str, Any]) -> None:
    """Remember confirmed removal so a failed branch deletion can resume safely."""
    if not entry.get("workspace_removed"):
        owned = entry["worktree_id"]
        removed = orca("worktree", "rm", "--worktree", f"id:{owned}", timeout=None)
        if removed.get("removed") is not True:
            raise StepError(f"Orca did not confirm removal of {entry['path']}")
        with state() as entries:
            if entries.get(agent) != entry:
                raise StepError("assignment changed; inspect remaining state")
            entries[agent]["workspace_removed"] = True
        entry["workspace_removed"] = True
    for branch in entry["branches"]:
        ref = f"refs/heads/{branch}"
        expected = entry["submitted"][branch]["oid"]
        if branch in worktree_branches().values():
            raise StepError(f"{branch} in use after workspace removal; kept")
        local = branch_head(branch)
        remote = remote_head(branch)
        if local not in (None, expected) or remote not in (None, expected):
            raise StepError(f"{branch} moved during removal; kept")
        if remote is not None:
            github_git([
                "git", "push", "--quiet", f"--force-with-lease={ref}:{expected}",
                "origin", f":{ref}",
            ])
        if local is not None:
            run(["git", "update-ref", "--no-deref", "-d", ref, expected])


def running(pid: int, command: str) -> bool:
    """Whether process ``pid`` is still the ``command`` that was started."""
    result = subprocess.run(
        ["ps", "-p", str(pid), "-o", "command="],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip().startswith(command)


def terminate(pid: int) -> None:
    """Stop ``pid`` and wait briefly for it to exit, so later checks do not see it."""
    with contextlib.suppress(ProcessLookupError):
        os.kill(pid, signal.SIGTERM)
        for _ in range(40):
            time.sleep(0.05)
            os.kill(pid, 0)


def stop_signing_agent(socket: str) -> None:
    env = {**os.environ, "SSH_AUTH_SOCK": socket}
    subprocess.run(["ssh-add", "-D"], env=env, capture_output=True, check=False)
    command = f"ssh-agent -a {socket}"
    for line in run(["ps", "-axo", "pid=,command="]).splitlines():
        pid, _, args = line.strip().partition(" ")
        if args.strip() == command:
            terminate(int(pid))
    Path(socket).unlink(missing_ok=True)
    expiry_file(Path(socket)).unlink(missing_ok=True)


def release_run(dry_run: bool) -> None:
    """Stop what this repository's launches left running: caffeinate, signing key.

    An ssh-agent another repository's run still records is left alone, since its
    agents may still be signing with it. So is one whose key has not expired: it
    stays recorded, and the next launch reuses it instead of asking 1Password.
    """
    common = common_dir()
    with runs() as recorded:
        mine = recorded.get(common)
        if not mine:
            return
        shared = {
            s for key, e in recorded.items() if key != common for s in e["sockets"]
        }
        awake = [pid for pid in mine["caffeinate"] if running(pid, "caffeinate ")]
        sockets = [s for s in mine["sockets"] if s not in shared]
        live = {s: e for s in sockets if (e := key_expires(Path(s))) is not None}
        expired = [s for s in sockets if s not in live]
        summary = f"caffeinate {awake or 'none running'}, signing agent {expired}"
        notes = [
            f"signing key in {s} stays loaded; it {key_lifetime(e)}."
            " `key --unload` removes it now"
            for s, e in live.items()
        ]
        if dry_run:
            print(f"stop    {summary}", *notes, sep="\n")
            return
        for pid in awake:
            terminate(pid)
        for socket in expired:
            stop_signing_agent(socket)
        if live:
            recorded[common] = {"caffeinate": [], "sockets": list(live)}
        else:
            del recorded[common]
    print(f"stopped {summary}", *notes, sep="\n")


def key(action: str | None, refresh: bool = False) -> int:
    """Print the loaded key's lifetime, or ``load`` (reusing a loaded key unless
    ``refresh``) or ``unload`` it.
    """
    email, source, allowed_signers = signing_settings()
    if action == "unload":
        socket = str(key_socket(source))
        stop_signing_agent(socket)
        with runs() as recorded:
            for common, entry in list(recorded.items()):
                if socket in entry["sockets"]:
                    entry["sockets"].remove(socket)
                if not entry["sockets"] and not entry["caffeinate"]:
                    del recorded[common]
        print("signing key: unloaded")
        return 0
    if action == "load":
        _, socket = launch_key(source, email, allowed_signers, refresh)
        record_run(socket, None)
        return 0
    if current := loaded_key(source, email, allowed_signers):
        expires = current[2]
    else:
        print(
            "signing key: not loaded; `key --load` reads it from 1Password, which"
            " asks the user"
        )
        return 1
    print(f"signing key: {key_lifetime(expires)}")
    return 0


NO_KEY = (
    "the agent signing key is not loaded; run `key` to check, then `key --load`"
    " while the user is present: it reads the key from 1Password, which asks them"
)


def loaded_agent_env() -> dict[str, str]:
    """The environment additions that sign with the loaded key and reach GitHub over
    HTTPS. Never asks 1Password: with no key loaded, it fails instead.
    """
    email, source, allowed_signers = signing_settings()
    current = loaded_key(source, email, allowed_signers)
    if not current:
        raise StepError(NO_KEY)
    public, socket, _ = current
    return agent_env(public, socket)


def print_env() -> int:
    """Print ``export`` lines for ``loaded_agent_env``."""
    for name, value in loaded_agent_env().items():
        print(f"export {name}={shlex.quote(value)}")
    return 0


def exec_command(command: list[str]) -> int:
    """Replace this process with ``command`` run in the current directory with
    ``loaded_agent_env``, so it exits with the command's own exit code.
    """
    if not command:
        raise StepError("exec needs a command: exec -- COMMAND [ARGS...]")
    env = {**os.environ, **loaded_agent_env()}
    try:
        os.execvpe(command[0], command, env)
    except OSError as exc:
        raise StepError(f"cannot run {command[0]}: {exc.strerror}") from exc


def leftovers(entries: dict[str, Any]) -> list[str]:
    """What a launch created that no recorded group accounts for any more.

    These are typically the remains of a cleanup done by hand: a worktree left
    behind, a branch that was never removed or that gained commits after its pull
    request merged, or a launch's caffeinate or signing agent that nothing recorded.
    An Orca workspace of a launch is a git worktree on an issue branch, so the
    worktree check reports it.
    """
    found = []
    paths = {e["path"] for e in entries.values()}
    branches = {b for e in entries.values() for b in e["branches"]}
    for path, branch in worktree_branches().items():
        if ISSUE_BRANCH.fullmatch(branch) and path not in paths:
            found.append(f"worktree {path} on {branch} belongs to no recorded group")
    refs = run(
        ["git", "for-each-ref", "--format=%(refname)"]
        + ["refs/heads/*/issue-*", "refs/remotes/origin/*/issue-*"]
    ).split()
    for ref in refs:
        branch = ref.removeprefix("refs/heads/").removeprefix("refs/remotes/origin/")
        name = branch if ref.startswith("refs/heads/") else f"origin/{branch}"
        if branch in branches or not ISSUE_BRANCH.fullmatch(branch):
            continue
        # An unmerged branch may be work in progress; only merged ones are judged.
        prs = run_json(
            ["gh", "pr", "list", "--head", branch, "--state", "merged"]
            + ["--json", "number,headRefOid"]
        )
        if not prs:
            continue
        number, head = prs[0]["number"], ref_head(ref) or ""
        if head == prs[0]["headRefOid"]:
            found.append(f"{name} is merged (PR #{number}) but was not deleted")
        else:
            found.append(
                f"{name} is at {head[:7]}, a commit PR #{number} did not merge; keep"
                " or drop it with the user"
            )
    if not entries:
        found += unrecorded_processes()
    return found


def unrecorded_processes() -> list[str]:
    """Caffeinate and signing agents a launch started that no run records.

    Launches made before the launcher recorded them, or whose record was lost, are
    otherwise never stopped.
    """
    with runs() as recorded:
        pids = {p for e in recorded.values() for p in e["caffeinate"]}
        sockets = {s for e in recorded.values() for s in e["sockets"]}
    awake = f"caffeinate -i -t {KEY_HOURS * 3600}"
    agent = f"ssh-agent -a {STATE_DIR / 'ssh-agent-'}"
    found = []
    for line in run(["ps", "-axo", "pid=,command="]).splitlines():
        pid, _, args = line.strip().partition(" ")
        args = args.strip()
        if args == awake and int(pid) not in pids:
            found.append(
                f"unrecorded caffeinate {pid}; verify ownership before stopping it"
            )
        elif args.startswith(agent):
            socket = args.removeprefix("ssh-agent -a ")
            if socket in sockets:
                continue
            found.append(
                f"unrecorded ssh-agent {pid} ({socket}); check ownership and other users"
            )
    return found


def clean(dry_run: bool) -> int:
    """Remove every merged group, then whatever its launch left running.

    Exits nonzero while anything is kept or left over, so a clean run is one that
    prints no ``keep``, ``FAILED`` or ``leftover`` line.
    """
    top = main_checkout()
    current = run(["git", "rev-parse", "--show-toplevel"]).strip()
    if os.path.realpath(current) != os.path.realpath(top):
        raise StepError("run clean from the main checkout")
    repo = run_json(["gh", "repo", "view", "--json", "nameWithOwner"])["nameWithOwner"]
    check_origin(repo)
    github_git(["git", "fetch", "--quiet", "--prune", "--no-write-fetch-head", "origin"])
    groups = recorded_groups()

    problems = 0
    remaining = dict(groups)
    for agent, entry in sorted(groups.items(), key=lambda item: item[1]["issues"]):
        try:
            if entry.get("repo") != repo:
                raise StepError("cannot confirm recorded repository")
            reasons = blockers(agent, entry, top)
            if reasons:
                problems += 1
                print(f"keep    {agent}")
                for reason in reasons:
                    print(f"          {reason}")
                continue
            if dry_run:
                print(f"remove  {agent} (Orca worktree)")
                del remaining[agent]
                continue
            remove_group(agent, entry)
            with state() as entries:
                if entries.get(agent) != entry:
                    raise StepError("assignment changed during cleanup; inspect remaining state")
                del entries[agent]
            del remaining[agent]
            print(f"removed {agent}")
        except StepError as exc:
            problems += 1
            print(f"{agent}: FAILED: {exc}", file=sys.stderr)

    if not dry_run:
        remaining = recorded_groups()
    if not remaining:
        release_run(dry_run)
    for leftover in leftovers(remaining if not dry_run else groups):
        problems += 1
        print(f"leftover  {leftover}")
    if not groups and not problems:
        print("Nothing to clean.")
    return 1 if problems else 0


def main() -> None:
    argv = sys.argv[1:]
    agent_args: list[str] | None = None
    if "--" in argv:
        split = argv.index("--")
        argv, agent_args = argv[:split], argv[split + 1 :]

    parser = argparse.ArgumentParser(description=USAGE)
    commands = parser.add_subparsers(dest="command", required=True)
    launch_parser = commands.add_parser("launch", help="start one agent per group")
    launch_parser.add_argument(
        "groups", nargs="+", metavar="GROUP", help="issues, bottom first: 14,27"
    )
    launch_parser.add_argument(
        "--agent",
        dest="agent_command",
        default="omp",
        help="agent CLI to start in each group's terminal (default: omp)",
    )
    launch_parser.add_argument(
        "--dry-run", action="store_true", help="check issues and print prompts only"
    )
    commands.add_parser("record", help="record submitted PRs (run by the agent)")
    status_parser = commands.add_parser(
        "status", help="show agent and PR state per group"
    )
    mode = status_parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--wait",
        action="store_true",
        help="wait until a group publishes new review heads, is done (and stays so for "
        f"{DONE_SETTLE:g} s), needs you, stopped or gone (exit 0), "
        f"timed out ({EXIT_TIMEOUT}), nothing is left to wait for "
        f"({EXIT_NOTHING_TO_WAIT}) or polls kept failing for "
        f"{FAILED_POLL_LIMIT / 60:.0f} minutes ({EXIT_POLL_FAILED})",
    )
    mode.add_argument(
        "--ack", action="store_true", help="mark the current state as seen"
    )
    status_parser.add_argument(
        "--interval",
        type=float,
        default=WAIT_INTERVAL,
        metavar="SECONDS",
        help=f"seconds between polls (default: {WAIT_INTERVAL:g})",
    )
    status_parser.add_argument(
        "--timeout",
        type=float,
        default=WAIT_TIMEOUT_HOURS,
        metavar="HOURS",
        help=f"give up after this long (default: {WAIT_TIMEOUT_HOURS:g})",
    )
    clean_parser = commands.add_parser("clean", help="remove merged groups")
    clean_parser.add_argument(
        "--dry-run", action="store_true", help="print what would be removed"
    )
    key_parser = commands.add_parser(
        "key", help="show when the agent signing key expires; load or unload it"
    )
    key_action = key_parser.add_mutually_exclusive_group()
    key_action.add_argument(
        "--load",
        dest="action",
        action="store_const",
        const="load",
        help=f"reuse the loaded key while it has {KEY_MIN_HOURS} hours left, else"
        f" read it from 1Password (asks the user) for {KEY_HOURS} hours",
    )
    key_action.add_argument(
        "--unload",
        dest="action",
        action="store_const",
        const="unload",
        help="remove it now",
    )
    key_parser.add_argument(
        "--refresh",
        action="store_true",
        help="with --load, read the key from 1Password even when the loaded one "
        "could be reused",
    )
    exec_parser = commands.add_parser(
        "exec",
        help="run a command, after `--`, with the environment `env` prints: "
        "exits with its exit code",
    )
    exec_parser.usage = "%(prog)s -- COMMAND [ARGS...]"
    commands.add_parser(
        "env",
        help="print export lines that sign with the loaded key and push over HTTPS",
    )
    args = parser.parse_args(argv)
    if agent_args is not None and args.command not in ("launch", "exec"):
        parser.error("arguments after `--` apply to launch and exec only")
    if args.command == "exec" and not agent_args:
        parser.error("exec needs a command: exec -- COMMAND [ARGS...]")
    if args.command == "key" and args.refresh and args.action != "load":
        parser.error("--refresh applies to --load only")
    if args.command == "status" and (args.interval <= 0 or args.timeout <= 0):
        parser.error("--interval and --timeout must be positive")

    if missing := [tool for tool in REQUIRED_TOOLS if shutil.which(tool) is None]:
        sys.exit(f"Missing tools: {', '.join(missing)}")
    try:
        needs_orca = args.command in ("status", "clean") or (
            args.command == "launch" and not args.dry_run
        )
        if needs_orca:
            if shutil.which(ORCA) is None:
                raise StepError(f"{ORCA} is not on PATH; run this in an Orca terminal")
            if not orca("status").get("runtime", {}).get("reachable"):
                raise StepError(
                    "Orca is not reachable; start Orca, then run this again"
                )
        if args.command == "launch":
            if agent_args is None:
                agent_args = DEFAULT_AGENT_ARGS.get(args.agent_command, [])
            code = launch(args.groups, args.agent_command, agent_args, args.dry_run)
        elif args.command == "record":
            code = record()
        elif args.command == "status":
            if args.wait:
                code = wait_for_change(args.interval, args.timeout)
            else:
                code = status(args.ack)
        elif args.command == "key":
            code = key(args.action, args.refresh)
        elif args.command == "env":
            code = print_env()
        elif args.command == "exec":
            code = exec_command(agent_args or [])
        else:
            code = clean(args.dry_run)
    except StepError as exc:
        sys.exit(f"FAILED: {exc}")
    sys.exit(code)


if __name__ == "__main__":
    main()
