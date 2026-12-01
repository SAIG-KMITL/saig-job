# How it works

Back to [README](../README.md).

## Big picture

```mermaid
flowchart LR
    U1[User A: saig-job CLI] -->|JSON line over Unix socket| D[saig-jobd]
    U2[User B: saig-job CLI] -->|JSON line over Unix socket| D
    D --> DB[(SQLite: jobs, gpu_usage)]
    D --> S[Scheduler tick every 1 s]
    S -->|docker run| C[Job container, --gpus device=0]
    S -->|on_busy_cmd / on_free_cmd| I[Inference]
    S -->|nvidia-smi| G[GPU memory]
```

## Steps for one job

1. The CLI reads `job.yaml` and sends `{"op": "submit", ...}` to the socket.
2. The daemon reads the caller's Linux user ID from the socket (`SO_PEERCRED`). It does not trust a name sent by the client.
3. The daemon checks the fields and limits, resolves mounts, and stores the job as `queued`.
4. Each tick, the scheduler:
   - reaps finished containers,
   - kills jobs that use more VRAM than `vram` times `watchdog_factor`,
   - picks the next jobs by fair share,
   - stops inference when the first job starts,
   - starts inference again after the queue has been empty for `idle_grace_s`.
5. The runner starts the container with `docker run --gpus device=0 --cpus N --memory MG --user UID:GID`. The job runs as the owner's Linux user. Two mounts are added: the current folder at `/work`, and the owner's home folder at the same path inside the container, with `HOME` set to it. The home mount keeps caches such as `~/.cache` and `pip install --user` between jobs. The daemon's timeout handles `timeout`.

## Fair share

Each user has a score: GPU seconds used, with an older use counting less. The score halves every `fairshare_halflife_s` (default 1 hour). The user with the lowest score goes first. Within a user, jobs go in submit order. If the first job does not fit in free VRAM, a later job that fits can start first (backfill).

## Files

| Path | Role |
|---|---|
| `saig_job/daemon.py` | Socket server, job checks, scheduler loop |
| `saig_job/cli.py` | Command line, parses `run -- <cmd>` |
| `saig_job/scheduler.py` | Queue, pause and restart of inference |
| `saig_job/fairshare.py` | Fair-share order |
| `saig_job/watchdog.py` | VRAM budget check |
| `saig_job/runner.py` | Docker or fake job runner |
| `saig_job/inference.py` | Stop, start and health check of inference |
| `saig_job/gpu.py` | GPU memory read (`nvidia-smi` or fake) |
| `saig_job/users.py` | UID to user name, limits, mount checks |

## Gotchas

- The daemon runs one scheduler loop and one lock. Requests and the scheduler take turns.
- The socket is open to all local users. Only the peer UID is used for identity, so a user cannot act as another user.
- Anyone who can use the Docker socket can run anything as root. Keep the daemon's user in the `docker` group only if you accept that.
- The job image comes from `defaults.image` in the config. Use a full image such as `python:3.12`, not a `-slim` one: PyTorch GPU jobs call Triton, which compiles small C helpers at run time and fails with `Failed to find C compiler` when the image has none. Jobs run as the user, so they cannot install a compiler themselves.
