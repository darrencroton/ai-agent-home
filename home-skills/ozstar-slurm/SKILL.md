---
name: ozstar-slurm
description: Run work on the Swinburne OzSTAR / Ngarrgu Tindebeek (NT) supercomputer, where the hostname is tooarrana1/2, farnarkle1/2 or trevor. Use when deciding whether a task can run directly on the login node or must go to the Slurm queue, when writing or submitting an sbatch script, starting an interactive session (sinteractive/srun), requesting GPUs, memory or node-local scratch, running job arrays or dependent jobs, or diagnosing a rejected, failed, killed or slow job there. Not for other machines.
---

# OzSTAR / NT Slurm

Site-specific facts for running work on OzSTAR and Ngarrgu Tindebeek. Generic Slurm knowledge is assumed; this covers what differs here and what fails silently if missed. Facts marked *(measured)* were verified on the system in December 2026 and are not in the site documentation: re-check them with `sbatch --test-only` if something behaves differently.

User documentation: <https://supercomputing.swin.edu.au/docs/> (job examples at `jobs/examples.html`, resources at `jobs/resources-and-interactive.html`).

## 1. Decide where the work runs

Three places, from lightest to heaviest:

| Where | Use for | Limits |
|---|---|---|
| Login node (where you are now) | Editing, git, building a single package, `module` queries, short smoke tests, small scripts, inspecting outputs, submitting and checking jobs | 4 cores per user; shared with everyone; long CPU-heavy processes are reniced and then killed; may reboot without notice |
| `sinteractive` | Interactive debugging or testing that needs more cores, more memory, a GPU or a compute-node environment, for minutes to an hour or so | Permitted walltime shrinks as the core count grows; no internet on compute nodes |
| `sbatch` | Anything long, parallel, memory-heavy, GPU, production or many-task | Up to 7 days walltime per job |

Rules of thumb for choosing:

- **Login node** when the task finishes in a few minutes, uses at most a few cores and a few GB of memory, and nothing else would suffer if it ran twice as long. A quick `pytest -x` on one module, `make` of a small project, a plot from an existing output file or a `--help` run are all fine.
- **`sinteractive`** when you need to iterate interactively but the task needs a full core count, real memory, a GPU or the compute-node CPU architecture: profiling, a debug run of the real code on a small input, building something large with `make -j`.
- **`sbatch`** for everything unattended: when in doubt, or when the run is expected to take more than about 10–15 minutes or is one of many runs.
- Do not work around the login-node limit by backgrounding (`nohup`, `&`, `tmux`) a heavy process there. Submit it.
- A full test suite of a scientific code, a parameter sweep, or anything whose cost is unknown goes to the queue. Measure it there first (sections 5 and 6).

## 2. Which cluster the job lands on

There is one Slurm controller, but **jobs go to the cluster of the login node `sbatch` runs on**, and the site's submit filter chooses the partition from the resources requested. Do not set `--partition` in normal use; set it only to send a job to another cluster from this login node (e.g. `--partition=trevor` or `skylake` in a dependency chain).

| Login node | Cluster | CPU nodes | GPU nodes |
|---|---|---|---|
| `tooarrana1/2` (nt.swin.edu.au) | Ngarrgu Tindebeek | AMD EPYC Milan, 64 cores, ~256 GB (some 512 GB / 1 TB) | 4× A100 80 GB per node (one Turin node with 2× RTX is also in `milan-gpu`) |
| `farnarkle1/2` (ozstar.swin.edu.au) | OzSTAR | Intel Skylake, 36 cores (32 requestable by CPU jobs), ~190 GB | 2× P100 12 GB per node (two nodes have V100s) |
| `trevor` (`ssh trevor` from a login node) | Trevor | 12-core Haswell VMs, small RAM | none; has outbound internet |

Check `hostname` before writing a job. Binaries, compiled extensions and Python/Conda environments built on one cluster are not reliable on the other: build on the login node of the cluster that will run the job, and keep separate build directories per cluster. Compute nodes on NT and OzSTAR have **no internet**: download inputs, `pip install` and fetch data beforehand on the login node (or as a Trevor job chained in with `--dependency`).

## 3. Write the job script

### Always set these

The defaults are traps. A job missing them is accepted and then dies.

- `--time`: the default walltime is **5 minutes** *(measured)*. The maximum is `7-00:00:00`. Asking for more is rejected with "Requested time limit is invalid".
- `--mem` (per node) or `--mem-per-cpu`: the default is **100 MB per CPU** *(measured)*. Bare numbers are MiB; use `G` for GiB. Memory is enforced by cgroups, so exceeding it gets the job OOM-killed. `--mem=0` and `--mem-per-cpu=0` are rejected.
- `--ntasks` / `--cpus-per-task`: the default is 1 core. For threaded code, also `export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK` (and the equivalent for numba, MKL and others) because the thread default is 1.
- `--output` / `--error`: put logs where they can be found, e.g. `--output=logs/%x-%j.out`. Relative paths resolve against the job's working directory (`--chdir` if set, otherwise where you ran `sbatch`), not a `cd` inside the script. Create the directory before submitting.

### Account

Each project has its own Slurm account, and a user may belong to one or several. Jobs without `-A` are charged to the user's default account. List the accounts with `sacctmgr -nP show assoc user=$USER format=account` and the default with `sacctmgr -nP show user $USER format=defaultaccount`. With a single account there is nothing to choose. With several, set `#SBATCH --account=<project>` when the work clearly belongs to one project, for example because its data lives in `/fred/<project>`; if it is unclear, ask the user rather than relying on the default.

### Memory per core cap

On NT, **about 60 GB per core** is the maximum *(measured: 56 GB per core accepted, 64 GB rejected)*. Over the cap, `sbatch` fails with the misleading **"allocation failure: Requested operation not supported on this system"**. To get more memory, request more cores: `-c 4 --mem=240G` is accepted where `-c 1 --mem=64G` is not. Requests above a standard node's RAM are routed to the large-memory nodes automatically, but queue longer. Size memory at about 125% of the measured peak rather than guessing high.

### Other site rules

- `--exclusive` is rejected (the same "not supported" error). Request the cores you need instead.
- Multi-node CPU jobs must use whole nodes: multiples of 64 cores on NT, 32 on OzSTAR. `--cpus-per-task` must divide the node's core count.
- GPU: `--gres=gpu:1` (up to `gpu:4` on NT, `gpu:2` on OzSTAR). The partition is chosen automatically. If the GPU model or memory matters, name the type, e.g. `--gres=gpu:a100:1` (list types with `sinfo -o '%P %G'`). Jobs asking for at most 4 cores per GPU on NT (2 on OzSTAR) start sooner.
- Node-local scratch: every job gets a private `$JOBFS` directory on local SSD/NVMe, capped at **100 MB** unless you request `--tmp=<size>` (e.g. `--tmp=20G`, per node; a multi-node job gets a separate one on each node). It is deleted when the job ends, so copy results out before the script exits. Do not use `--gres=tmp:...`. Use `$JOBFS` for many-small-file or heavy temporary I/O rather than `/fred`.
- Load modules inside the job script, not in `~/.bashrc`. Find real names and versions with `module spider <name>` (then `module spider <name>/<version>` for prerequisites). Never guess a version.
- `scontrol update` on your own jobs is disabled. To change a queued job, `scancel` it and resubmit.

### Where files go

- `/home/$USER`: 20 GB quota, backed up. For code and config only.
- `/fred/<project>/...`: project storage for inputs and outputs, not backed up. Job output belongs here.
- `$JOBFS`: per-job local scratch, gone at job end.
- Check usage with `quota`.

### Template

```bash
#!/bin/bash
#SBATCH --job-name=<name>
#SBATCH --account=<project>
#SBATCH --time=02:00:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --output=logs/%x-%j.out
##SBATCH --gres=gpu:1          # GPU jobs only
##SBATCH --tmp=20G             # only if using $JOBFS
##SBATCH --array=0-9           # arrays: use %x-%A_%a.out for --output

set -euo pipefail

module load <package>/<version>     # from `module spider`

export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK

cd /fred/<project>/<path>
srun ./my_program input.dat
```

Patterns, adapted from the site's examples page:

- **MPI**: `--ntasks=N`, `--mem-per-cpu=...`, load the matching compiler and `openmpi` modules, launch with `srun` or `mpirun`.
- **Parameter sweep**: `--array=0-N` with `$SLURM_ARRAY_TASK_ID` (0-based fits bash arrays; the maximum index is 2047). Limit concurrency with `--array=0-999%50`. Prefer arrays when each task runs longer than about 10 minutes.
- **Many short tasks**: pack them into one single-node job with `--nodes=1 --ntasks=8 --cpus-per-task=1 --mem=2G` (memory covering all concurrent steps), then `seq 1 1000 | xargs -n 1 -P "$SLURM_NTASKS" srun -n 1 --cpus-per-task=1 --mem=250M --exact ./my_program`.
- **Pipelines**: `jid=$(sbatch --parsable a.sh); sbatch --dependency=afterok:$jid b.sh`.

## 4. Interactive sessions

```bash
sinteractive --time=01:00:00 --cpus-per-task=4 --mem=8G            # CPU
sinteractive --time=00:30:00 --cpus-per-task=4 --mem=16G --gres=gpu:1  # GPU
```

`sinteractive` is a thin wrapper around `srun --pty`, so it accepts the same flags. It needs an interactive terminal. An agent without a TTY should instead run a one-off command on a compute node with `srun --time=... --cpus-per-task=... --mem=... <command>`, which blocks until it completes, or submit a short `sbatch` job. If a session is refused, reduce the cores or the time. Exit as soon as you are done: the allocation is held until then.

## 5. Before submitting

1. Run `sbatch --test-only script.sh`. It validates the resource request against the real limits, reports the partition and estimated start time, and queues nothing. It does not check paths, modules or the commands in the script.
2. Check `showbf` for what would start immediately and `qinfo` for free nodes, cores and GPUs per partition. Fitting a request under the backfill window can save hours of queueing.
3. For an unknown workload, submit one short, representative test (one array element, or the real problem size per task with fewer steps, `--time=00:15:00`) and size the real run from its report before launching the full set.

## 6. Monitoring and diagnosis

- `squeue --me`: your queued and running jobs. Check at intervals suited to the job's length; don't loop on it every few seconds. For a pipeline, use `--dependency` rather than polling.
- `sacct -j <id> --format=JobID,JobName,State,ExitCode,Elapsed,MaxRSS,ReqMem,Timelimit`: state and exit codes of finished jobs. `MaxRSS` is the largest single task, not the node total, but `jobreport` can read lower than it *(measured)*: size `--mem` from the larger of the two.
- `jobreport <id>`: CPU, memory and GPU efficiency with tips. The same report is appended to the end of every job's output file. Use it to right-size the next submission: memory at about 125% of peak, and for CPU-bound jobs about 75% or better CPU efficiency.
- `sjob <id>`: full details of a job (wraps `scontrol show job`).
- Web Job Monitor: <https://supercomputing.swin.edu.au/monitor/> (give the link to the user for live per-node usage).
- `scancel <id>` to cancel a job.

Reading failures:

| Symptom | Likely cause |
|---|---|
| `State=TIMEOUT` after about 5 minutes | `--time` missing |
| `OUT_OF_MEMORY` or an oom-kill message in the log | `--mem` missing (100 MB per CPU default) or too small |
| "Requested operation not supported on this system" at submit | Over about 60 GB per core, `--exclusive`, or another disallowed request |
| "Requested time limit is invalid" | `--time` over 7 days |
| Import, illegal-instruction or library errors on the node that do not happen on the login node | Environment built on the other cluster, or a module not loaded inside the script |
| Network or download failure in the job | Compute nodes have no internet |
| Pending for a long time, reason `Resources` or `Priority` | No free capacity of that shape, or other work ranks higher: check `showbf`, and shrink the request only if the work genuinely fits in less |

## 7. Inside a sandboxed agent session

When `SANDBOX_RUNTIME=1` is set, the session runs in an OS sandbox (for example a project-manager campaign). If its policy enables Slurm, Slurm is reached through the sandbox as below; otherwise every Slurm command fails at once.

- `sbatch`, `squeue`, `scancel`, `sacct`, `sinfo`, `scontrol show` and `sacctmgr show` work, but `squeue`, `sacct` and `scancel` see only the jobs this sandbox submitted. `srun`, `salloc` and `sinteractive` fail at once: use a short `sbatch` job instead of section 4.
- The job script must be a file the sandbox can write, and the job runs inside the same sandbox on its compute node. There, `srun` and further submission fail, so run the program directly (`./my_program`, threads, or several processes on one node) rather than through `srun`.
- MPI: by default `mpirun` fails even on one node (`opal_ifinit: socket() failed`), as does an MPI build run as a single process; the same message from `mpicc` is harmless. Build without MPI and run separate processes instead. If the sandbox policy sets `"slurm": {"allowLocalBinding": true}`, `mpirun` works inside a job on one node. Multi-node MPI is never available.
- `--export`, `--export-file` and `--get-user-env` are refused: set variables in the script. `--output`, `--error` and `--input` are opened from inside the sandbox, so they must be writable or readable there; the `%x`, `%j`, `%A`, `%a`, `%N` and `%u` patterns work.
- `$JOBFS` and the job's `$TMPDIR` are writable; `/tmp` is private to the sandbox. A job that fails before its script starts leaves no output file: read its exit code with `sacct`.
