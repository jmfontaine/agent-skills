---
name: python-profiling
description: Find and measure Python bottlenecks. Use for a performance audit, a slow operation or regression, high CPU or memory use, async stalls, profiling with Tachyon, or checking whether an optimization helped. Choose representative workloads, distinguish waiting from computation, and rank findings backed by measurements. Not a general code review or permission to change code.
compatibility: Needs local command execution and a Python environment for the workload. The optional Bash launcher needs uv and an installed uv-managed CPython 3.15. On macOS it uses codesign and plutil on a private copy. Benchmarks use pyperf when available.
---

# Python Profiling

Find which work matters to the caller, then measure how much of it can be avoided.
A hot function is not necessarily waste. A profile locates work; it does not measure
how much faster a change would make the application.

## Choose the Scope

For a bounded `research` assignment, reuse applicable measurements. Check whether
the input, environment or code changed enough to affect the decision. Run only
measurements that fit the remaining limits and state what you could not establish.

- **Audit:** trace common operations from public entry points through their callers,
  tests and examples. Pick a few frequent or costly paths, including one realistic
  end-to-end case. Cover distinct workloads rather than every function. Report what
  you did not cover.
- **Investigation:** start with the reported input, symptom and environment. Treat the
  report as evidence. Reduce the case while preserving the symptom. Compare with a
  nearby fast case to isolate what changes. Stop once you can explain the difference
  or identify the next measurement needed.
- **Validation:** start with the claimed improvement, baseline and candidate. Check
  that both produce the same observable results and do the same required work.
  Go straight to [Benchmarking](references/benchmarking.md) or
  [Memory](references/memory.md). Profile only to explain a difference.

Keep the investigation read-only. Use the repository's scratch location for probes
and results, or a fresh temporary directory if it has no convention. Never change the
checkout, lockfile, project environment or machine settings to get a measurement.
Only run trusted code. Avoid real credentials, live services and writes to user data.

## Prepare Before Measuring

1. Record the revision and any relevant local changes, Python version and build,
   platform and dependency versions. Read the project's supported versions and
   normal run commands. Use a stable checkout; if a concurrent edit changes the code
   under test, discard that comparison. Never reset someone else's work.
2. Define one unit of work and the metric that matters, such as time per request,
   peak bytes per page or event loop delay. Choose a typical input and a larger one
   that tests how cost scales. Separate cold starts from steady state, hits from
   misses, and serial from concurrent use when those differences matter.
3. Reuse realistic fixtures. Replace external I/O at the boundary, not the code under
   study. Record what the replacement excludes. Consume lazy results, await tasks
   and check output and operation counts outside the timed region. Keep setup out
   unless it is part of the question.
4. Prepare and smoke-test probes even on a busy machine. Reserve comparative timings
   for a quiet machine. If asked to wait, stop after preparation and say what is
   ready. Never stop other workloads or present noisy timings as a speedup.

## Locate the Cost

Choose the smallest experiment that distinguishes the likely causes. Run timing,
profiling and allocation tracing in **separate processes**.

- **Elapsed time:** sample wall time first. Compare CPU samples on the same workload
  to separate computation from waiting. Check I/O counts, lock contention and queue
  depth before blaming the function that waits.
- **Async stalls:** sample running tasks, then include suspended tasks to see what
  they await. Many tasks can wait at once. Their samples do not add up to elapsed
  time. Check throughput and latency under contention as well as the fast path.
- **Repeated work:** count calls or operations per input. Use project counters or
  `python -m cProfile -s cumulative "$probe"` in the workload's own environment.
  Inspect both self and cumulative time. Nested cumulative times overlap; tracing
  overhead can exaggerate the cost of small functions.
- **Memory:** follow [Memory](references/memory.md) to distinguish temporary peaks,
  retained objects and process memory.

### Sample With Tachyon

Prefer CPython 3.15's
[sampling profiler](https://docs.python.org/3.15/library/profiling.sampling.html) when
the workload supports it. A 3.15 profile does not establish behavior on another version.
If the interpreter, dependencies or permissions rule it out, use counters or the tracing
profiler on the relevant Python instead. Say which evidence is missing.

On macOS, read [macOS Setup](references/macos.md) before using the launcher. Run
from the project root. Set `launcher` to the absolute path of `scripts/tachyon.sh`
beside this skill, `probe` to the workload script and `out` to a fresh results
directory. Choose only the relevant runs:

```bash
bash "$launcher" run --mode=wall --collapsed -o "$out/wall.txt" "$probe"
bash "$launcher" run --mode=cpu --collapsed -o "$out/cpu.txt" "$probe"
bash "$launcher" run --async-aware --async-mode=all --collapsed -o "$out/tasks.txt" "$probe"
```

The launcher selects an installed uv-managed CPython 3.15. In a project it uses
`uv run --isolated --locked` with that interpreter. It honors default groups. Pass
`--no-default-groups`, `--group NAME` or `--extra NAME` **before** `run` to change
that selection. Pass script arguments after the script. Outside a project it runs
Python directly, without installing dependencies. Use `--standalone` before `run`
for a self-contained probe inside a project. Do not use it to bypass a lock error.
For another project manager, use its isolated environment and invoke
`python -m profiling.sampling run` directly if permitted.

Check that the workload completed and the profile contains its frames. Repeat the
operation within the probe if startup dominates or too few samples land in it.
In collapsed stacks, weight each stack by its trailing count, not by the number of
lines. Compare hot caller paths, not just leaf names. Confirm a suspected cause
with an independent count, allocation measurement or controlled change of input.

## Validate and Report

Test a promising explanation with a small counterfactual in scratch space or an
existing candidate revision. Follow [Benchmarking](references/benchmarking.md).
Distinguish an isolated opportunity from a measured end-to-end gain. Check the
relevant supported Python versions before generalizing. A win that breaks ordering,
error behavior, cancellation or memory bounds is not a valid optimization.

Report in chat unless asked for a file. Lead with the answer and the scope of the
measurement. Rank findings by user impact, confidence, effort and regression risk.
For each, give the code location, input, measured baseline and comparison with units,
why the cost occurs, and how to reproduce it without private data or scratch paths.
Label hypotheses and untested versions. Include negative results when they rule out
a tempting change. If nothing stands out, say so.

Stop at recommendations. Only implement changes or file issues when requested. For
approved issues use `github-workflow` if installed. Remove temporary probes and raw
results once the task is done, except artifacts the user asked to keep.
