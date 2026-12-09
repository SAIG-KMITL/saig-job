# Web UI

Back to [README](../README.md). Admin setup: [Web UI admin](web-admin.md). Unknown word? See [Words used here](glossary.md).

The web UI is a web page for saig-job. You can do everything the `saig-job` command does: see the queue, send jobs, read logs, cancel jobs, manage files and open a shell. You only need a browser.

## Open it

1. Open `https://<server>:8443` in your browser. Ask your admin for the address and port.
2. The browser may warn that the certificate is not trusted. This is normal for a self-signed certificate. Accept the warning. See [Web UI admin](web-admin.md#tls-certificate).

## Log in

Use your **Linux user name and password**. These are the same ones you use to log in to the server.

- Too many wrong passwords in a short time block new tries for a while. Wait, then try again.
- You stay logged in until you are idle for a while (default 1 hour), or until the session is too old (default 12 hours). Then you log in again.

## Pages

| Page | Address | What you do there |
|---|---|---|
| Dashboard | `/` | See GPU memory in use, your running and queued jobs, your limits, a GPU memory chart for the last hour, and your recent jobs. |
| Jobs | `/jobs` | Search jobs, filter by status, sort columns, and cancel one job or several. Admins can also show everyone's jobs. |
| Job detail | `/jobs/<id>` | Read the live log, search it, see job details, and read the job file. Cancel, clone, or copy the CLI command. |
| New job | `/submit` | Build a job with a form or a YAML file. The plan is checked as you type. Submit it. |
| Files | `/files` | Browse your folders, edit and preview files, upload files and folders, and run a file as a job. |
| Terminal | `/terminal` | Open a shell in the browser. You can have several tabs. |
| Guide | `/guide` | Read a short tour and these guide pages. |
| Admin | `/admin` | Admins only. See all jobs, totals per user, and system status. |

### Jobs

- Click a row to open the job.
- Use the row's menu to view logs, clone a job, or cancel it. Cancel asks you to confirm.
- Tick several rows and choose **Cancel selected** to stop them together.

### New job

- The **Form** tab and the **YAML** tab stay in sync.
- The **Plan** card shows errors, or a summary and the queue position. It also shows the matching `saig-job run` command.
- **Submit** sends the job. Keep **Follow logs after submit** on to open the job log right away.

### Files

- **Drop files or folders** from your computer onto the page to upload them. Drop them on a folder row to upload into that folder.
- Drag rows onto a folder to **move** them.
- Uploads show progress in a panel at the bottom right. If a name already exists, choose **Replace**, **Keep both**, or **Skip**. You can apply the choice to all files.
- Click a text file to edit it. Save with **Ctrl+S** (**Cmd+S** on Mac).
- If the file changed on disk while you edit, choose **Reload** or **Overwrite**.
- **Create job** on a `.py` or `.ipynb` file opens **New job** with the file filled in.

### Terminal

- Each tab is a shell as your Linux user. It starts in your home folder.
- Leaving the page keeps your shells open. Close a tab to end its shell.
- If a shell ends, a banner shows the exit code. Click **Restart** to open a new one.

## Keyboard shortcuts

| Keys | Action |
|---|---|
| Ctrl+K (Cmd+K on Mac) | Open search and run a command |
| g then d | Go to Dashboard |
| g then j | Go to Jobs |
| g then n | Go to New job |
| g then f | Go to Files |
| g then t | Go to Terminal |
| g then g | Go to Guide |
| ? | Show the shortcut list |
| Esc | Close a window or menu |
| Ctrl+Enter | Submit the job (New job page) |
| Ctrl+S | Save the open file (Files page) |

Press `g`, then the second key, within one second.

In the Files list, Enter opens, Backspace goes up a folder, Delete deletes, F2 renames, and Ctrl+C, Ctrl+X and Ctrl+V copy, move and paste.

## Security

- **Everything runs as you.** Files, jobs and the terminal use your Linux user's rights. You cannot see or change files that your Linux user cannot.
- **Log out on shared computers.** Anyone with the open page can use your session until it ends.
- **Use `https://` only.** The login cookie is sent only over HTTPS.
- **Sessions end.** A session ends after it is idle for a set time, and after a maximum time even if you are active. Your admin sets both times.
