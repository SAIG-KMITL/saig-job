# Getting your files onto the server

Back to [README](../README.md). Part of [Getting started](getting-started.md).

You usually write the notebook on your own computer, then run it on the server. There are several ways to move files there.

> [!NOTE]
> You only need **one** of these. Pick the one that fits, skip the rest.

| Way | Best for | Needs |
|---|---|---|
| [Web UI](#web-ui-drag-and-drop) | The easiest: drag files into the browser | A browser |
| [scp / rsync](#scp-or-rsync-copy-straight-over) | Quick copy from a terminal | Nothing extra |
| [GitHub](#github-push-then-pull) | Code you change often | A GitHub repo |
| [Kaggle](#kaggle-download-datasets) | Big datasets from Kaggle | A Kaggle account and API key |

Put everything inside a folder in your home folder, for example `~/my-project`. Jobs can only run from there.

## Web UI: drag and drop

Open **Files** in the web UI, go to your project folder, and drag files or whole folders from your computer onto the list. To get results back, right-click a file or folder and choose **Download** (folders come as a zip). See [web-ui](web-ui.md#files).

## scp or rsync: copy straight over

Run these **on your own computer**, not on the server.

Copy one file:

```bash
scp train.ipynb your-user@server:~/my-project/
```

Copy a whole folder:

```bash
scp -r my-project your-user@server:~/
```

`rsync` is better when you copy the same folder again and again: it only sends files that changed.

```bash
rsync -av --exclude .venv my-project/ your-user@server:~/my-project/
```

- `-a` keeps the folder structure, `-v` lists what it copies.
- `--exclude` skips folders you don't need on the server.

**Getting results back** works the same way, just swap the two sides:

```bash
scp -r your-user@server:~/my-project/results .
```

> [!TIP]
> VS Code users: the "Remote - SSH" extension lets you open the server folder directly and drag files in.

## GitHub: push, then pull

Good when you edit code often. On **your computer**:

```bash
git add train.ipynb
git commit -m "update notebook"
git push
```

On **the server** (first time):

```bash
cd ~
git clone https://github.com/you/my-project.git
```

After that, to get new changes:

```bash
cd ~/my-project
git pull
```

> [!NOTE]
> Don't put big datasets or model files in git. Use scp or Kaggle for those. A private repo needs a login on the server: a [personal access token](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens) or an SSH key.

## Kaggle: download datasets

Downloading straight to the server is much faster than downloading to your laptop and copying it up.

1. On kaggle.com, go to your account settings and create an API token. This downloads `kaggle.json`.
2. Copy it to the server and lock it so only you can read it:

   ```bash
   scp kaggle.json your-user@server:~/
   ssh your-user@server
   mkdir -p ~/.kaggle && mv ~/kaggle.json ~/.kaggle/ && chmod 600 ~/.kaggle/kaggle.json
   ```

3. Make a second job file just for the download, `download.yaml`, in your project folder:

   ```yaml
   name: download-data
   command: bash -c "pip install --user -q kaggle && ~/.local/bin/kaggle datasets download -d OWNER/DATASET --unzip -p data"
   vram: 1
   ```

   Then send it (`submit` takes a file name):

   ```bash
   cd ~/my-project
   saig-job submit download.yaml -f
   ```

   Replace `OWNER/DATASET` with the part of the dataset's URL after `kaggle.com/datasets/`. The files land in `~/my-project/data`.

See the [Kaggle API docs](https://github.com/Kaggle/kaggle-api) for more.

> [!WARNING]
> `kaggle.json` is like a password. Never put it in git or share it.

## Next

Back to [Getting started](getting-started.md#step-2-list-the-packages-you-need).
