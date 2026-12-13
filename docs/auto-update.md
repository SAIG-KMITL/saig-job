# Auto update

Back to [README](../README.md). Unknown word? See [Words used here](glossary.md).

Every push to `main` updates the server by itself. The GitHub workflow `.github/workflows/deploy.yml` does this:

```
push to main ─► test (GitHub machine): ruff, pytest, UI tests, UI build
                  │ all pass
                  ▼
                deploy (the server): wait until no job runs ─► sudo ./install.sh --yes --wait-idle
                  ─► check saig-jobd and saig-jobw are active
```

- **Waits for running jobs.** Restarting the daemon fails running jobs, so the install waits until none run (`utils/wait_idle.py`, checks every 60 s). New jobs may still start while it waits, so on a busy server it can wait a long time (up to 3 days, then the run fails).
- **Keeps your config.** `/etc/saig-job/config.yaml` is never changed by an update.
- **One at a time.** If more pushes come while a deploy waits, only the newest one runs.

## Set it up once

The server runs a GitHub **self-hosted runner**: a small program that asks GitHub for work. GitHub never connects in, so the server can stay behind the lab network.

1. Make a user for the runner:
   ```
   sudo useradd -m saig-runner
   ```
2. Install bun for that user (the installer builds the web UI with it):
   ```
   sudo -iu saig-runner bash -c 'curl -fsSL https://bun.sh/install | bash'
   ```
3. On GitHub open the repo, then **Settings** > **Actions** > **Runners** > **New self-hosted runner**, pick **Linux**.
4. Run the commands GitHub shows as `saig-runner` (`sudo -iu saig-runner`), in `~/actions-runner`. When `config.sh` asks for labels, type `saig-job`.
5. Start it as a service (from `~/actions-runner`, as your admin user):
   ```
   sudo ./svc.sh install saig-runner
   sudo ./svc.sh start
   ```
6. Let the runner run only the installer as root. Make `/etc/sudoers.d/saig-runner` with `sudo visudo -f /etc/sudoers.d/saig-runner`:
   ```
   saig-runner ALL=(root) NOPASSWD: /home/saig-runner/actions-runner/_work/saig-job/saig-job/install.sh --yes --wait-idle
   ```
7. Test it: on GitHub open **Actions** > **deploy** > **Run workflow**.

## Day to day

| Want | Do |
|---|---|
| Update now | **Actions** > **deploy** > **Run workflow** |
| See why it waits | Open the running **deploy** job; it logs how many jobs run |
| Stop updates for a while | **Actions** > **deploy** > **...** > **Disable workflow** |
| Update by hand | `sudo ./install.sh --wait-idle` (or without `--wait-idle` to restart now) |

Change the wait between checks with `IDLE_POLL_S`, for example `IDLE_POLL_S=30 sudo ./install.sh --wait-idle`.
