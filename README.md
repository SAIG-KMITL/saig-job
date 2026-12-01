# saig-job

saig-job lets many people share one graphics card (GPU) on a Linux server without getting in each other's way.

You tell it what command to run and how much GPU memory it needs. It puts your job in a line (the **queue**). When there is enough free memory, it runs your job. When it finishes, you can read the output.

> [!NOTE]
> New here? Start with [Getting started](docs/getting-started.md). It walks you through running your first notebook step by step.

## Quick start

Run a Jupyter notebook on the GPU:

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

This puts the program in `/opt/saig-job`, adds the `saig-job` command, writes the settings file to `/etc/saig-job/config.yaml` (an existing one is kept), and starts the background service `saig-jobd`.

## More

| Page | Read it when |
|---|---|
| [Getting started](docs/getting-started.md) | You want to run your first job |
| [Getting your files onto the server](docs/copy-files.md) | Your notebook is on your own computer (scp, GitHub, Kaggle) |
| [job.yaml explained](docs/job-yaml.md) | You want to know each setting in the job file |
| [Commands](docs/usage.md) | You want to know every command |
| [Common problems](docs/troubleshooting.md) | Something went wrong |
| [How it works](docs/how-it-works.md) | You want to know what happens behind the scenes |
| [Words used here](docs/glossary.md) | You see a word you don't know |
