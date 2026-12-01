# Usage

Back to [README](../README.md).

## Commands

| Command | What it does |
|---|---|
| `saig-job init` | Write a `job.yaml` template in the current folder. |
| `saig-job check [file]` | Validate `job.yaml` (default). Does not submit. |
| `saig-job submit [file]` | Send `job.yaml` to the daemon. |
| `saig-job run --vram N [options] -- <cmd...>` | Submit one command without a file. |
| `saig-job status [--all]` | List your jobs. Admins can add `--all`. |
| `saig-job logs ID [-f]` | Print a job's output. `-f` keeps reading until the job ends. The same output is kept in `saig-job-ID.log` in your home folder. |
| `saig-job cancel ID` | Cancel a queued or running job. |

Example output of a submit:

```
Submitted job 6
Log file:   /home/saigtest/saig-job-6.log
Follow it:  saig-job logs 6 -f
```

`saig-job logs` prints `Log file: <path>` to stderr, then the job output to stdout, so piping stays clean.

When you have no jobs, `saig-job status` prints:

```
No jobs yet. Start one with: saig-job run --vram 4 -- <command>
```

Use `--config PATH` before the command, or set `SAIG_JOB_CONFIG`, to pick a config file.

## job.yaml

```yaml
name: my-train          # optional, default is the folder name
command: python train.py --epochs 20   # required
vram: 12                # GB, required
cpus: 1                 # optional
mem: 6                  # GB, optional
timeout: 4h             # optional: 30m, 4h, 90s
mounts: ["datasets:/data:ro", "out:/out"]  # shared folders, see below
env: {WANDB_MODE: offline}
```

The current folder is mounted at `/work` in the container. The job starts there. The folder must be inside your home folder or your jobs folder, otherwise the job is rejected.

### Mounts

- A name in the admin's `mount_allowlist` (for example `datasets`) is shared and read-only.
- Any other name is your own folder: `out:/out` mounts `<jobs_root>/<your user>/out` at `/out`. It is created if missing.
- Absolute host paths and `..` are rejected.

## Limits

- `vram` must be above 0 and at most the card size minus the reserve (32 GB card, 1 GB reserve: up to 31).
- Your own limit can be lower. The error tells you the number to use.
- `timeout` is capped by your limit.
- You can have only a few queued jobs at once (your `max_queued`).

Example error:

```
saig-job: vram 40 is above the 32 GB card; use 31 or less
```

## Job states

`queued`, `running`, `done`, `failed`, `cancelled`, `killed` (over its VRAM budget), `timeout`.
