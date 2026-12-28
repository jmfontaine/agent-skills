# Memory

Use [tracemalloc](https://docs.python.org/3/library/tracemalloc.html) for allocations
traced by Python. A snapshot shows blocks still alive at that point, not every
allocation made since the previous snapshot. A brief peak can disappear between
two snapshots.

## Measure the Peak

In a fresh process, prepare inputs and warm up before tracing unless startup or input
construction is part of the question. Keep the result alive for as long as the real
caller does. For example, measure a consumer that processes records one at a time
without collecting them into a list:

```python
import tracemalloc


def measure(consume):
    tracemalloc.start()
    try:
        baseline, _ = tracemalloc.get_traced_memory()
        tracemalloc.reset_peak()
        result = consume()
        current, peak = tracemalloc.get_traced_memory()
        return result, current - baseline, peak - baseline
    finally:
        tracemalloc.stop()
```

Run with tracing initially off. The last two values are the change in live traced
bytes at return and the peak above baseline, not process memory. Check the result
outside the measurement. Compare the same input sizes in fresh processes. For a
stream, vary the number of records separately from the batch size. A peak tied to
batch size calls for a different fix from growth tied to total records.

## Locate Retention

In a separate run, call `tracemalloc.start(10)` before the suspected allocations.
After warmup take `before = tracemalloc.take_snapshot()`. Run equal batches and
drop completed results as the application would. At the same boundary after each
batch take `after = tracemalloc.take_snapshot()`. Inspect positive `size_diff` and
`count_diff` entries from `after.compare_to(before, "lineno")`. Group by
`"traceback"` when multiple callers allocate on the same line. Do not accumulate
snapshots or logs in the measured loop.

Check whether the increase levels off at a documented cache limit. Allocation sites
show where objects came from, not what holds them. Identify the owner before calling
it a leak. If process memory grows but traced memory stays flat, investigate native
buffers, allocator reuse and subprocesses separately. Compare operating system
measurements with the same units and process boundaries. Never describe a process
high-water mark as current usage or use a traced run to claim a timing improvement.
