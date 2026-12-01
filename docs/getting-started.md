# Getting started

Back to [README](../README.md).

This page takes you from nothing to your first finished job. The example runs a **Jupyter notebook** (`.ipynb`), since that is the most common case. Running a `.py` script instead is [at the end](#running-a-python-script-instead). Don't know a word? See [Words used here](glossary.md).

## The idea in one picture

```
 you ──► saig-job ──► queue (waiting line) ──► GPU runs your notebook ──► output shown live
```

The server has one GPU. Many people want to use it. Instead of everyone running at the same time (and crashing each other), everyone hands their job to saig-job. It runs jobs in turn, or a few at once when they fit in memory.

> [!IMPORTANT]
> Your notebook runs **by itself, top to bottom**, like pressing "Run All". You don't click cells while it runs. Prints show up live in the log. Plots and tables are not saved anywhere unless your notebook saves them to files.

## Step 1: Log in and go to your project folder

```bash
ssh your-user@server
cd ~/my-project        # the folder with your .ipynb file
```

Wrote the notebook on your own computer? Copy it over first with scp, GitHub or Kaggle: see [Getting your files onto the server](copy-files.md).

Your job sees this folder as `/work` and starts there. Files the notebook writes there (models, CSVs, plots) stay there after the job ends.

> [!NOTE]
> The folder must be inside your home folder (`~`).

## Step 2: List the packages you need

Make a file called `requirements.txt` in your project folder with the packages your notebook imports, one per line:

```
torch
pandas
matplotlib
```

saig-job installs them for you before the notebook runs. The first run takes a while; later runs skip what is already installed. No packages needed? Skip this step.

## Step 3: Make a job file

```bash
saig-job init
```

This makes `job.yaml`. Open it (`nano job.yaml` is the easiest editor) and set two lines:

```yaml
notebook: train.ipynb
vram: 12
```

- `notebook`: your notebook's file name.
- `vram`: how many GB of GPU memory it needs. Guess a little above what it uses.

Every setting is explained in [job.yaml explained](job-yaml.md).

## Step 4: Check it

```bash
saig-job check
```

This finds mistakes in [`job.yaml`](job-yaml.md) without running anything. If a number is too big, the message tells you the number to use.

## Step 5: Send it

```bash
saig-job submit -f
```

`-f` means "follow": you see the job's messages live. You get a short summary first:

```
Submitted job 6
Job:             my-train (job 6)
Uses:            12 GB GPU memory, 1 CPU, 8 GB RAM
Time limit:      4 hours (job stops after this)
Folder in job:   /home/you/my-project  ->  /work  (read and write)
Home in job:     /home/you  ->  /home/you  (read and write, saved between jobs)
Log file:        /home/you/saig-job-6.log
Follow it:       saig-job logs 6 -f
```


Pressing **Ctrl+C** only stops watching. The job keeps running.

## Step 6: Get your results

```bash
saig-job status      # is it done?
```

When the status is `done`, your results are the files your notebook saved in the project folder, plus the log (`saig-job logs 6` or `~/saig-job-6.log`). To copy them to your computer, see [copy-files](copy-files.md#1-scp-or-rsync-copy-straight-over). All outputs are inside.

If the status is `failed`, run `saig-job logs 6` to see the error. The error shows the line that broke. Also see [Common problems](troubleshooting.md).

Other useful commands:

```bash
saig-job logs 6 -f   # watch job 6 again
saig-job gpu         # how busy is the GPU?
saig-job cancel 6    # stop job 6
```

## Tips for notebooks

- Use **paths relative to the notebook** (`data/train.csv`), not paths from your laptop.
- Save what you need to files (`model.save(...)`, `df.to_csv(...)`). Variables are gone when the job ends.
- Downloaded models (for example in `~/.cache/huggingface`) are kept, so the next run is faster.
- Cells that wait for input (`input()`, widgets) will hang. Remove them.

## Running a Python script instead

Same steps, with a simpler `command`:

```yaml
command: python train.py --epochs 20
vram: 12
```

Here `requirements.txt` is **not** installed for you. See [command](job-yaml.md#command) for how to add it.

## Next

- Every setting in the job file: [job.yaml explained](job-yaml.md)
- Every command: [Commands](usage.md)
- Something broke: [Common problems](troubleshooting.md)
