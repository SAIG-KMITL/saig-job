# Common problems

Back to [README](../README.md).

## "vram 40 is above the 32 GB card; use 31 or less"

You asked for more GPU memory than allowed. Use the number in the message.

## "No module named jupyter" or "No module named X"

The package isn't installed. Add it to `requirements.txt` in your project folder and submit again. This works with [`notebook`](job-yaml.md#notebook). With `command`, see [command](job-yaml.md#command).

## My notebook failed

Run `saig-job logs ID`. The error shows the line that broke. Fix the notebook and submit again.

## `&&` or `cd` in my command doesn't work

`command` isn't run by a shell. Wrap it: `bash -c "cd sub && python train.py"`. See [command](job-yaml.md#command).

## My job is stuck on `queued`

Other jobs are using the GPU. Run `saig-job gpu` to see how much memory is free and how many jobs are waiting. Your job starts when enough memory is free and it is your turn. Asking for less `vram` can help it start sooner.

## My job was `killed`

It used much more GPU memory than its `vram` value. Raise [`vram`](job-yaml.md#vram) in `job.yaml` and submit again.

## My job ended with `timeout`

It ran longer than `timeout`. Raise [`timeout`](job-yaml.md#timeout) (for example `timeout: 8h`), up to your limit.

## "notebook train.ipynb not found in ..."

The name in `notebook:` doesn't match a file in your project folder. Check the spelling and that you ran `saig-job` from the project folder.

## "workdir must be inside your home folder or your saig-job folder"

You ran `saig-job` from a folder outside your home folder. `cd` into a folder under `~` and try again.

## "Failed to find C compiler"

Some PyTorch code needs a C compiler while it runs. The job image (the base system your job runs in) has none. Ask your admin to set a full image like `python:3.12` (not a `-slim` one) in the settings file. You can't install a compiler yourself because jobs don't run as admin.

## I pressed Ctrl+C. Is my job gone?

No. Ctrl+C only stops watching. Use `saig-job status` to see it and `saig-job cancel ID` to stop it.

## Where is my output?

- `saig-job logs ID`
- Or the file `saig-job-ID.log` in your home folder.
