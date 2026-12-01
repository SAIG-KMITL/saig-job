# job.yaml explained

Back to [README](../README.md). New? Read [Getting started](getting-started.md) first.

`job.yaml` is a small text file in your project folder. It tells saig-job **what to run** and **what it needs**. Make one with `saig-job init`, then edit it in any text editor.

The format is YAML: one setting per line, written as `name: value`. Text after `#` is a comment and is ignored.

## Full example

```yaml
name: my-train
notebook: train.ipynb
vram: 12
cpus: 1
mem: 6
timeout: 4h
mounts: ["datasets:/data:ro", "out:/out"]
env: {WANDB_MODE: offline}
```

`vram` and one of `notebook` or `command` are required. Run `saig-job check` after editing to catch mistakes.

## Each setting

| Setting | Required? | What it means | Example |
|---|---|---|---|
| `name` | No | A label for the job, shown in `saig-job status`. Default: the folder name. | `my-train` |
| `notebook` | One of these two | A notebook to run top to bottom. See [below](#notebook). | `train.ipynb` |
| `command` | One of these two | A command to run instead, as you would type it in a terminal. | `python train.py` |
| `vram` | **Yes** | GB of GPU memory your job needs. | `12` |
| `cpus` | No | How many CPU cores. | `2` |
| `mem` | No | GB of normal memory (RAM). | `16` |
| `timeout` | No | Stop the job after this long. Use `s`, `m` or `h`. | `30m`, `4h` |
| `mounts` | No | Extra folders the job can see. See [below](#mounts). | `["out:/out"]` |
| `env` | No | Environment variables for the job. | `{WANDB_MODE: offline}` |

If you leave out `cpus`, `mem` or `timeout`, the admin's defaults are used. `saig-job submit` prints the real values it used.

## `notebook`

The easy way to run a Jupyter notebook. saig-job:

1. installs the packages in `requirements.txt`, if the project folder has one,
2. installs the tools it needs to run notebooks, if missing,
3. runs every cell in order, starting in the notebook's own folder, with output shown live.

- The path is from your project folder, for example `train.ipynb` or `notebooks/train.ipynb`.
- Lines like `%time` or `!ls` work.
- Results are only kept if your notebook saves them to files.

## `command`

Use this instead of `notebook` to run a script or any other program.

- The job starts in your project folder (seen as `/work` inside the job).
- `command` is **not** run by a shell. Things like `&&`, `|`, `>` or `cd` don't work by themselves. To use them, wrap the line in `bash -c`:

  ```yaml
  command: bash -c "pip install --user -r requirements.txt && python train.py"
  ```


## `vram`

- How much GPU memory to ask for, in GB.
- Not sure? Run your code once on a small setting and look at `nvidia-smi`, then add a little extra.
- Too small is risky: if the job uses much more than `vram`, it is stopped (state `killed`).
- Too big is slow: your job waits longer for that much free memory.
- The maximum is the card size minus a small reserve (for example 31 on a 32 GB card). Your own limit may be lower; the error tells you the number to use.

## `timeout`

- Default and maximum are set by the admin. `saig-job submit` shows the one you got.
- When time runs out, the job is stopped with state `timeout`.

## `mounts`

A mount makes an extra folder visible inside the job. Each entry is `name:/path-in-job`. Add `:ro` at the end for read-only.

- If `name` is a shared folder your admin set up (for example `datasets`), you get it read-only.
- Any other name is your own private folder. `out:/out` gives you a folder called `out` in your jobs space, seen as `/out` in the job. It is made for you if missing.
- Full server paths (like `/etc`) and `..` are not allowed.

You often don't need mounts: your project folder and home folder are always there. See [where your files are](usage.md#where-your-files-are-inside-a-job).

## `env`

Environment variables, written as `{NAME: value, OTHER: value}`. Example: `{WANDB_MODE: offline, HF_HOME: /home/you/.cache/huggingface}`.

## Without a file (quick tests only)

For a quick one-off test you can skip `job.yaml` with `saig-job run`. Prefer `job.yaml` for real work: it is saved, easy to edit and easy to run again.

```bash
saig-job run --vram 4 -- python train.py
```

Everything after `--` is the `command`. Run `saig-job run --help` for the other options.
