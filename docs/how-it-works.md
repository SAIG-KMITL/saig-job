# How it works

Back to [README](../README.md). Unknown word? See [Words used here](glossary.md).

## Big picture

There are three parts:

- **`saig-job`**: the command you type.
- **`saig-jobd`**: a background program (daemon) that owns the queue and starts jobs.
- **`saig-jobw`**: the web UI. It serves the web page over HTTPS, checks logins, and runs each user's work as that user. See [Web UI admin](web-admin.md).

`saig-job` and `saig-jobw` talk to `saig-jobd` through a special file called a **Unix socket** (a way for programs on the same machine to send messages to each other).

```mermaid
flowchart LR
    B[Browser] -->|HTTPS| W[saig-jobw web UI, root]
    W -->|per user, setuid| WK[User worker, runs as you]
    WK -->|message over socket| D[saig-jobd]
    U1[User A: saig-job] -->|message over socket| D
    U2[User B: saig-job] -->|message over socket| D
    D --> DB[(Database: jobs, GPU use)]
    D --> S[Check every 1 second]
    S -->|docker run| C[Your job in a container]
    S -->|pause / restart| I[Inference service]
    S -->|nvidia-smi| G[GPU memory]
```

## What happens to one job

1. `saig-job submit` reads `job.yaml` and sends it to the daemon.
2. The daemon asks Linux who sent it (using `SO_PEERCRED`, a Linux feature that tells the real user behind a socket). Nobody can pretend to be someone else.
3. The daemon checks the settings and limits, then saves the job as `queued`.
4. Every second the daemon:
   - notices jobs that finished,
   - stops jobs using much more VRAM than they asked for (more than `vram` x `watchdog_factor`),
   - picks the next jobs (see "Who goes next"),
   - pauses the inference service when the first job starts,
   - restarts inference once the queue has been empty for `idle_grace_s` seconds.
5. It starts your job with Docker, as your own Linux user, with your project folder at `/work` and your home folder at its usual path.

## Who goes next (fair share)

Each user has a score: how much GPU time they used lately. Old use counts less; the score halves every `fairshare_halflife_s` (default 1 hour). Lowest score goes first. So if you used the GPU a lot just now, others get a turn before you.

Your own jobs run in the order you sent them. One exception: if your next job doesn't fit in free memory but a later one does, the later one can go first (called **backfill**), so the GPU isn't left idle.

## Code map

| File | Job |
|---|---|
| `saig_job/cli/` | The `saig-job` command: parse, format, send to the daemon |
| `saig_job/daemon/` | Socket server (`server.py`), checks (`service.py`), reply format (`protocol.py`) |
| `saig_job/web/app.py` | The `saig-jobw` web server: HTTPS, routes, startup |
| `saig_job/web/auth.py`, `session.py` | Login with PAM and the session timeouts |
| `saig_job/web/privdrop.py` | The per-user worker: runs as the logged-in user |
| `saig_job/web/api/` | JSON API for jobs, GPU, files and admin |
| `saig_job/web/ws/` | Live logs (`logs.py`) and the terminal (`terminal.py`) |
| `saig_job/web/pty.py`, `fileops.py` | Shell (pty) and file operations, run as the user |
| `saig_job/web/static/` | The built web page (made from `ui/`) |
| `saig_job/jobs/` | Job spec checks (`spec.py`), job database (`store.py`), status names (`status.py`), notebook jobs |
| `saig_job/scheduling/` | Queue (`scheduler.py`), who goes next (`fairshare.py`), VRAM limit (`watchdog.py`) |
| `saig_job/runtime/runner.py` | Starts jobs with Docker (or a fake runner for tests) |
| `saig_job/gpu/` | GPU memory reading (`gpu.py`) and inference stop/start/health (`inference.py`) |
| `saig_job/accounts/` | User names, limits, folder checks (`users.py`), password checks with PAM (`pam.py`) |
| `saig_job/core/` | Config (`config.py`), logging (`log.py`), colors (`color.py`) |
| `ui/src/app/` | Web page start: app shell, router, routes, shortcuts |
| `ui/src/api/` | Calls to the server (HTTP, WebSocket, uploads) and shared types |
| `ui/src/pages/<page>/` | One folder per page: the page and its own parts |
| `ui/src/components/`, `stores/`, `utils/`, `styles/` | Shared UI parts, app state, helpers, colors and CSS |
| `ui/tests/`, `tests/` | Tests, in the same folders as the code they test |
| `utils/` | Admin tools, e.g. `wait_idle.py` (used by `install.sh --wait-idle`) |

## Notes for admins

- The daemon has one main loop and one lock, so requests and the scheduler take turns.
- Any local user can talk to the socket, but identity comes from Linux, not from the message.
- The web UI runs as root, but every action (jobs, files, terminal) runs as the logged-in user. See [Web UI admin](web-admin.md).
- The GPU is locked to root, so only jobs (started by the root daemon) can use it. `install.sh` writes `/etc/modprobe.d/saig-job-gpu.conf` to do this.
- A reboot (or reloading the `nvidia` module) is needed for the lock to apply. Check with `ls -l /dev/nvidia*`: it should show `crw------- root root`.
- Keep users out of the `docker` group. Anyone in it can do anything as root and can reach the GPU without a job. `install.sh` lists the members it finds and how to remove them. Only put the daemon's user there if you accept that.
- To skip the GPU lock, run `SAIG_GPU_LOCK=0 sudo ./install.sh`.
- The job image is `defaults.image` in the settings file. Use a full image like `python:3.12`, not `-slim`: PyTorch (through Triton) compiles small C code at run time and fails with `Failed to find C compiler` without one.
