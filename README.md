# saig-job

Share one GPU between Linux users. Each job runs in a Docker container and declares how much GPU memory (VRAM) it needs. Jobs wait in a fair-share queue. Inference is paused while jobs run and started again when the queue is empty.

## Install (admin, once)

```bash
sudo ./install.sh
```

This copies the program to `/opt/saig-job`, links the commands, writes the config to `/etc/saig-job/config.yaml` (kept if it exists), and starts the `saig-jobd` service.

## Quick start

```bash
cd my-project
saig-job init                 # writes job.yaml
$EDITOR job.yaml              # set command and vram (GB)
saig-job check                # validate the job
saig-job submit              # queue it
saig-job status
saig-job logs 1 -f            # follow the output
```

One-off command:

```bash
saig-job run --vram 4 -- python train.py --epochs 2
```

## More

| Topic | Page |
|---|---|
| Commands, job.yaml fields, limits | [docs/usage.md](docs/usage.md) |
| How the daemon, queue and GPU pause work | [docs/how-it-works.md](docs/how-it-works.md) |

Install the daemon as a service with `saig-jobd.service`. Edit the paths in it first.
