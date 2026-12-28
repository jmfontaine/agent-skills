# Benchmarking

Choose the smallest workload that can disprove the claim. If parsing accounts for a
small part of a request, report both parsing time and request time. Do not turn a
percentage of samples into a predicted speedup.

## Compare Like With Like

- Prefer an existing focused benchmark. Otherwise write one scratch driver shared
  by both revisions. Check the imported module path in each environment. A stale
  editable install can make two checkouts measure the same code.
- Hold interpreter build, inputs, dependencies, concurrency and machine conditions
  fixed within each pair. If a dependency or interpreter is the change under test,
  vary that one factor. Compare versions in separate pairs.
- Verify results first. Recreate consumed iterators and mutable inputs. Keep work
  such as fixture construction out of the timed function unless callers pay that
  cost. For a cache hit, seed once and verify a hit. For a miss, ensure the key is
  absent on every iteration without growing the cache indefinitely.
- When measuring async work, reuse the loop unless startup is the question. Await
  all work. At fixed concurrency, check both operations per second and the latency
  distribution. A higher average rate can hide worse tail latency.

## Run Without a Profiler

Use [pyperf](https://pyperf.readthedocs.io/) for repeated measurements. For a locked
uv project, supply it only to the benchmark environment. From each checkout run the
same driver, setting `python` to the same interpreter path, `bench` to the driver's
absolute path and `result` to a fresh file in the results directory:

```bash
uv run --locked --isolated --python "$python" --with pyperf python "$bench" -o "$result"
```

A driver can register `pyperf.Runner().bench_func("decode", decode, payload)` after
preparing its input. The function must do the work on every call. Use the same
benchmark name on both sides. Check the tool versions match. Compare the two files
with the baseline first:

```bash
uv run --no-project --isolated --with pyperf python -m pyperf compare_to \
    "$out/before.json" "$out/after.json" --table
```

If the project already supplies the runner, use its command instead. If no runner
is available and installing one is out of scope, use repeated uninstrumented batches
with a monotonic clock. Report the batch size, number of runs, median and spread;
do not claim statistical significance.

## Decide What the Result Supports

Repeat close results in reverse order on a quiet machine. Check warnings and inspect
variation before treating a difference as real. Report absolute cost, relative
change and the unit of work. A result within the noise is inconclusive, not proof
of equality. Express the fraction of time saved as `(before - after) / before`.
Note which versions, inputs or concurrency levels regress. Prefer no
change if the saving is smaller than the added cost or risk.
