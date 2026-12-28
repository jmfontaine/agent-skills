# macOS Setup

Tachyon samples a separate process. On macOS, the target Python executable may need
[permission to be inspected](https://docs.python.org/3.15/howto/remote_debugging.html#macos).
Use the bundled `scripts/tachyon.sh` for trusted local workloads you launch yourself.
It supports `run`, not attaching to an existing process.

## What the Launcher Changes

On first use it copies the installed uv-managed CPython 3.15 distribution into a
private directory under `${XDG_CACHE_HOME:-$HOME/.cache}/tachyon`. It signs only the
copied interpreter, ad hoc, with `com.apple.security.get-task-allow`. That makes a
process running this copy easier to inspect. Keep secrets out of it and never use it
as the default Python. The cache key includes the resolved installation name and
executable digest. A new Python patch release gets a new copy on demand.

The launcher uses that interpreter for both the sampler and the program it starts.
Project dependencies go into a fresh environment for each run, not into the copy.
The signed copy persists. To retire it, remove only the corresponding cache entry
when no profiling run is using it. Never sign the original interpreter, change system
security settings, grant broader entitlements or use `sudo`.

## If Sampling Fails

- **Python not found:** the launcher expects an installed uv-managed CPython 3.15.
  Do not change the project's Python pin. Use the project's existing profiler if
  installing another interpreter is outside the request.
- **Lock or dependency error:** check the working directory, `requires-python`,
  lockfile and dependency groups. Do not regenerate the lock or import packages
  from a different Python version. Use the project's supported runtime instead.
- **Permission denied:** check the signature with `codesign --verify --strict` and
  the entitlement with `codesign --display --entitlements -` on the cached binary.
  Check the probe's `sys.executable` and `sys.base_prefix` outside the measurement.
  The executable may be in a temporary environment, but the base should point to
  the private copy. If policy still blocks inspection, report it and use an
  in-process profiler.
- **No useful samples:** check the target's own exit and output. A short script may
  finish before the sampler starts. Repeat the measured work inside the script,
  not the environment setup.
