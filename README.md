# saig-job

saig-job lets many people share one graphics card (GPU) on a Linux server without getting in each other's way.

You tell it what command to run and how much GPU memory it needs. It puts your job in a line (the **queue**). When there is enough free memory, it runs your job. When it finishes, you can read the output.

> [!NOTE]
> New here? Start with [Getting started](docs/getting-started.md). It walks you through running your first notebook step by step.

## Quick start

Use the web UI: open `https://<server>:8443` in a browser and log in with your Linux user name and password. See the [web UI guide](docs/web-ui.md).

Or use the command line. Run a Jupyter notebook on the GPU:

```bash
cd my-project        # has train.ipynb and requirements.txt
saig-job init        # make a job.yaml file
nano job.yaml        # set "notebook" and "vram"
saig-job check       # check the file for mistakes
saig-job submit -f   # send the job and watch it
```

In [`job.yaml`](docs/job-yaml.md):

```yaml
notebook: train.ipynb
vram: 12   # GB of GPU memory
```

saig-job installs the packages in `requirements.txt`, then runs the notebook top to bottom. You see its output live.

A plain script works too: `command: python train.py`.

## Install (admin only, once)

```bash
sudo ./install.sh
```

This puts the program in `/opt/saig-job`, adds the `saig-job` command, writes the settings file to `/etc/saig-job/config.yaml` (an existing one is kept), and starts the background services `saig-jobd` (jobs) and `saig-jobw` (web UI, port 8443 by default). It also makes a self-signed certificate for the web UI if none exists.

Installing from source builds the web UI fresh every time, so the machine needs [bun](https://bun.sh) (a normal `curl -fsSL https://bun.sh/install | bash` install in your own account is found even under sudo). Without bun, the installer uses a UI that is already built if one exists, and warns that it may be old. Without either, it stops with a message.

## More

| Page | Read it when |
|---|---|
| [Web UI guide](docs/web-ui.md) | You want to use saig-job in a browser |
| [Web UI admin](docs/web-admin.md) | You set up the web UI, its port, certificate or login |
| [Getting started](docs/getting-started.md) | You want to run your first job |
| [Getting your files onto the server](docs/copy-files.md) | Your notebook is on your own computer (scp, GitHub, Kaggle) |
| [job.yaml explained](docs/job-yaml.md) | You want to know each setting in the job file |
| [Commands](docs/usage.md) | You want to know every command |
| [Auto update](docs/auto-update.md) | You want the server to update itself on every push to main |
| [Common problems](docs/troubleshooting.md) | Something went wrong |
| [How it works](docs/how-it-works.md) | You want to know what happens behind the scenes |
| [Words used here](docs/glossary.md) | You see a word you don't know |
