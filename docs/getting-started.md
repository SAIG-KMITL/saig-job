# Getting started

Back to [README](../README.md).

This page takes you from nothing to your first finished job. A job runs whatever you would type in a terminal, or a notebook. Your project can be a Python script, a notebook, a shell script, or any other command. Don't know a word? See [Words used here](glossary.md).

## The idea in one picture

```
 you ──► saig-job ──► queue (waiting line) ──► GPU runs your job ──► output shown live
```

The server has one GPU. Many people want to use it. Instead of everyone running at the same time (and crashing each other), everyone hands their job to saig-job. It runs jobs in turn, or a few at once when they fit in memory.

> [!IMPORTANT]
> Your job runs **by itself, from start to finish**. You can't type answers while it runs, so any prompt that waits for input will hang. Prints show up live in the log. Plots, tables and models are not saved anywhere unless your job saves them to files.

## Step 1: Log in and go to your project folder

```bash
ssh your-user@server
cd ~/my-project        # your project folder
```

Wrote the files on your own computer? Copy them over first with scp, GitHub or Kaggle: see [Getting your files onto the server](copy-files.md).

Your job sees this folder as `/work` and starts there. Files the job writes there (models, CSVs, plots) stay there after the job ends.

> [!NOTE]
> The folder must be inside your home folder (`~`).

## Step 2: List the packages you need

Make a file called `requirements.txt` in your project folder with the packages your project imports, one per line:

```
torch
pandas
matplotlib
```

For a **notebook** job, saig-job installs these for you before the notebook runs. The first run takes a while; later runs skip what is already installed. For a **script or command** job, saig-job does not install them: add the install to your command (see [command](job-yaml.md#command)). No packages needed? Skip this step.

## Step 3: Make a job file

```bash
saig-job init
```

This makes `job.yaml`. Open it (`nano job.yaml` is the easiest editor) and set `vram` plus one line that says what to run:

| Your job is | Line in `job.yaml` | Quick test with no file (`saig-job run`) |
|---|---|---|
| A script or any command | `command: python train.py --epochs 20` | `saig-job run --vram 4 -- python train.py` |
| A notebook | `notebook: train.ipynb` | Not available. Use `job.yaml`. |

```yaml
command: python train.py --epochs 20
vram: 12
```

- `command`: your command, written as you would type it in a terminal. It starts in your project folder.
- `notebook`: your notebook's file name. Its cells run top to bottom, like pressing "Run All".
- `vram`: how many GB of GPU memory it needs. Guess a little above what it uses.

Use only one of `command` or `notebook`. Every setting is explained in [job.yaml explained](job-yaml.md).

## Step 4: Check it

```bash
saig-job check
```

This finds mistakes in [`job.yaml`](job-yaml.md) without running anything. If a number is too big, the message tells you the number to use.

## Step 5: Send it

```bash
saig-job submit -f
```

`-f` means "follow": you see the job's messages live, and the log file path. You get a short summary first:

```
Submitted job 6
Job:             my-train (job 6)
Uses:            12 GB GPU memory, 1 CPU, 8 GB RAM
Time limit:      4 hours (job stops after this)
Folder in job:   /home/you/my-project  ->  /work  (read and write)
Home in job:     /home/you  ->  /home/you  (read and write, saved between jobs)
```


Pressing **Ctrl+C** only stops watching. The job keeps running.

> [!TIP]
> Prefer clicking? The web UI's **New job** page does the same thing. It builds the job from a form or a YAML file, and checks it as you type. See [Web UI](web-ui.md).

## Step 6: Get your results

```bash
saig-job status      # is it done?
```

When the status is `done`, your results are the files your job saved in the project folder, plus the log (`saig-job logs 6` or `~/saig-job-6.log`). To copy them to your computer, see [copy-files](copy-files.md). All outputs are inside.

If the status is `failed`, run `saig-job logs 6` to see the error. The error shows the line that broke. Also see [Common problems](troubleshooting.md).

Other useful commands:

```bash
saig-job logs 6 -f   # watch job 6 again
saig-job gpu         # how busy is the GPU?
saig-job cancel 6    # stop job 6
```

## Tips

- Use **paths relative to your project folder** (`data/train.csv`), not paths from your laptop.
- Save what you need to files (`model.save(...)`, `df.to_csv(...)`). Variables are gone when the job ends.
- Downloaded models (for example in `~/.cache/huggingface`) are kept, so the next run is faster.
- For a notebook: cells that wait for input (`input()`, widgets) will hang. Remove them.
- A `command` is not run by a shell. For `&&`, `|` or `>`, wrap it in `bash -c`. See [command](job-yaml.md#command).

## Next

- Every setting in the job file: [job.yaml explained](job-yaml.md)
- Every command: [Commands](usage.md)
- Something broke: [Common problems](troubleshooting.md)
