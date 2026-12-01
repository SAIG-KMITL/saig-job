# Commands

Back to [README](../README.md). New? Read [Getting started](getting-started.md) first. The job file has its own page: [job.yaml explained](job-yaml.md).

## Commands

| Command | What it does |
|---|---|
| `saig-job init` | Make a [`job.yaml`](job-yaml.md) template in this folder. |
| `saig-job check [file]` | Check [`job.yaml`](job-yaml.md) for mistakes. Does not run it. |
| `saig-job submit [file] [-f]` | Send [`job.yaml`](job-yaml.md) to the queue. `-f` shows the output and the log file path live. |
| `saig-job run --vram N [options] [-f] -- <command>` | Quick test without a file. Everything after `--` is your command. For real work use [`job.yaml`](job-yaml.md). |
| `saig-job status [--all]` | List your last 5 jobs. Admins can add `--all` to see everyone's last 5. |
| `saig-job queue` | List all waiting and running jobs, from every user. |
| `saig-job gpu` | Show how much GPU memory is used, free, and how many jobs wait. |
| `saig-job logs [ID] [-f]` | Show a job's output. No ID means your newest job. `-f` keeps showing new lines until the job ends. |
| `saig-job cancel ID` | Stop a waiting or running job. |

> [!TIP]
> Ctrl+C while following (`-f`) only stops watching. The job keeps running. To stop the job, use `saig-job cancel ID`.

### What the output looks like

`saig-job status`:

```
ID  STATUS   NAME   VRAM (GB)  TIME                 EXIT
6   running  train  4          1 minute             -
5   done     eval   2          1 minute 30 seconds  0
```

`saig-job queue` adds an `OWNER` column so everyone can see who runs what:

```
ID  STATUS   OWNER  NAME   VRAM (GB)  TIME                 EXIT
6   running  alice  train  4          1 minute             -
7   queued   bob    eval   2          -                    -
```

`saig-job gpu`:

```
GPU:            32 GB card, 1 GB kept back
Jobs use:       15 GB (2 running)
Free for jobs:  16 GB
Waiting:        3 jobs (1 yours)
                [###############...............] 15/31 GB
```

When a followed job ends you see a line like `Job 6 done, exit 0, took 12 minutes 4 seconds`. The command then exits with the job's exit code, so scripts can tell if the job worked (0 = worked).

## Where your files are inside a job

Your job runs in a closed box (a container, see [glossary](glossary.md)). It can only see these folders:

| On the server | Inside the job | Kept after the job? |
|---|---|---|
| The folder you ran `saig-job` from | `/work` (the job starts here) | Yes |
| Your home folder, e.g. `/home/you` | Same path, `/home/you` | Yes |
| Extra folders from [`mounts`](job-yaml.md#mounts) | Where you said | Yes |

Because your home folder is kept:

- `pip install --user` packages (in `~/.local`) stay installed.
- Downloaded models in `~/.cache` (like Hugging Face) stay downloaded.

Jobs run as **your own user**, so files they make belong to you.

## Limits

- [`vram`](job-yaml.md#vram) must be more than 0 and at most the card size minus a small reserve. Example: 32 GB card, 1 GB reserve, so at most 31.
- Your admin can give you a lower limit. The error tells you the number to use.
- [`timeout`](job-yaml.md#timeout) can't be longer than your limit.
- You can only have a few jobs waiting at once.

## Job states

| State | Meaning |
|---|---|
| `queued` | Waiting in line |
| `running` | Running now |
| `done` | Finished fine |
| `failed` | Your command ended with an error |
| `cancelled` | You stopped it |
| `killed` | Used much more GPU memory than it asked for |
| `timeout` | Ran longer than `timeout` |

## Extra settings

- **Colors:** shown only in a terminal. Set `NO_COLOR=1` to turn them off, `FORCE_COLOR=1` to keep them when piping. `NO_COLOR` wins if both are set.
- **Settings file:** saig-job looks for it in this order: `--config PATH` (before the command), then the `SAIG_JOB_CONFIG` variable, then `~/.config/saig-job/config.yaml`, then `/etc/saig-job/config.yaml`. So `ssh server saig-job status` works too.
- `saig-job logs` prints the `Log file:` line to stderr and the output to stdout, so `saig-job logs 6 > out.txt` saves only the output.
