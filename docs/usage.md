# Usage

Back to [README](../README.md).

## Commands

| Command | What it does |
|---|---|
| `saig-job init` | Write a `job.yaml` template in the current folder. |
| `saig-job check [file]` | Validate `job.yaml` (default). Does not submit. |
| `saig-job submit [file] [-f]` | Send `job.yaml` to the daemon. `-f` then follows the job's output until it ends. |
| `saig-job run --vram N [options] [-f] -- <cmd...>` | Submit one command without a file. `-f` follows its output too. |
| `saig-job status [--all]` | List your jobs with status, name, VRAM, time and exit code. Admins can add `--all` to see everyone's jobs, with an OWNER column. |
| `saig-job gpu` | Show GPU memory in use, free memory and how many jobs are waiting. |
| `saig-job logs [ID] [-f]` | Print a job's output. Without ID it shows your newest job. `-f` keeps reading until the job ends. The same output is kept in `saig-job-ID.log` in your home folder. |
| `saig-job cancel ID` | Cancel a queued or running job. |

Ctrl+C while following stops the follow only. The job keeps running, and the CLI prints how to cancel it.

Example of `submit -f`:

```
Submitted job 6
Job:             my-train (job 6)
Uses:            4 GB GPU memory, 1 CPU, 8 GB RAM
Time limit:      4 hours (job stops after this)
Folder in job:   /home/saigtest/gputest  ->  /work  (read and write)
Home in job:     /home/saigtest  ->  /home/saigtest  (read and write, saved between jobs)
Log file:        /home/saigtest/saig-job-6.log
Follow it:       saig-job logs 6 -f

<job output>
Job 6 done, exit 0, took 12 minutes 4 seconds
```

The last line goes to stderr. Its exit code is the job's exit code when the job finished with one. Otherwise it is 0 for done and 1 for failed, killed, timeout or cancelled.

Example of `gpu`:

```
GPU:            32 GB card, 1 GB kept back
Jobs use:       15 GB (2 running)
Free for jobs:  16 GB
Waiting:        3 jobs (1 yours)
                [###############...............] 15/31 GB
```

Example of `status`:

```
ID  STATUS   NAME   VRAM (GB)  TIME                 EXIT
6   running  train  4          1 minute             -
5   done     eval   2          1 minute 30 seconds  0
```

Colors: the output is colored only in a terminal. Set `NO_COLOR` (any value) to turn colors off. Set `FORCE_COLOR` (any value) to keep colors in a pipe. If both are set, `NO_COLOR` wins.

Example output of a submit:

```
Submitted job 6
Job:        my-train (job 6)
Uses:       4 GB GPU memory, 1 CPU, 8 GB RAM
Time limit: 4 hours (job stops after this)
Folder in job:  /home/saigtest/gputest  ->  /work  (read and write)
Home in job:    /home/saigtest  ->  /home/saigtest  (read and write, saved between jobs)
Extra folder: /srv/datasets -> /data (read only)
Log file:       /home/saigtest/saig-job-6.log
Follow it:      saig-job logs 6 -f
```

The `Folder in job` and `Home in job` lines show where your files are inside the job. Read them before you start: they tell you what the job can see and what it keeps.

`saig-job logs` prints `Log file: <path>` to stderr, then the job output to stdout, so piping stays clean.

When you have no jobs, `saig-job status` prints:

```
No jobs yet. Start one with: saig-job run --vram 4 -- <command>
```

The config is found in this order: `--config PATH` before the command, then `SAIG_JOB_CONFIG`, then `~/.config/saig-job/config.yaml` if it exists, then `/etc/saig-job/config.yaml`. So plain `ssh host saig-job ...` works without a login shell.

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

### Folders in a job

Two folders are always available inside the job:

- **Current folder** goes to `/work`. The job starts there. It is the folder you ran `saig-job` from. Changes you make there are saved to it.
- **Home folder** goes to the same path inside the job, for example `/home/saigtest` stays `/home/saigtest`. `HOME` is set to it, so caches are kept between jobs, like on Slurm:
  - `pip install --user` puts packages under `~/.local`, which is kept.
  - Hugging Face models go to `~/.cache/huggingface` (or wherever you point `HF_HOME`, if that is under your home folder). They are kept.
  - `~/.cache` in general is kept.

Jobs run as your own user. Files a job writes are owned by you, the same as files you make by hand. A job cannot write as another user.

The current folder must be inside your home folder or your jobs folder, otherwise the job is rejected. If your home folder is missing, the job fails before it starts and says so.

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
