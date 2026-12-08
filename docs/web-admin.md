# Web UI admin

Back to [README](../README.md). For users: [Web UI guide](web-ui.md). Unknown word? See [Words used here](glossary.md).

The web UI runs as the service `saig-jobw`. It runs as root, so it can log users in and start their jobs and shells as them. The settings are in the `web:` block of `/etc/saig-job/config.yaml`.

## Settings

Every key is optional. This table shows the defaults.

| Key | Default | What it does |
|---|---|---|
| `bind` | `"0.0.0.0"` | Address to listen on. `0.0.0.0` means all addresses. |
| `port` | `8443` | HTTPS port. |
| `tls_cert` | `/etc/saig-job/tls/cert.pem` | Certificate file. |
| `tls_key` | `/etc/saig-job/tls/key.pem` | Private key file. |
| `session_idle_s` | `3600` | Log a user out after this many seconds with no activity. |
| `session_max_s` | `43200` | Log a user out after this many seconds, active or not. |
| `login_max_fails` | `5` | Wrong passwords allowed per user and address... |
| `login_window_s` | `300` | ...inside this many seconds. |
| `upload_chunk_mb` | `8` | Size of each upload piece. |
| `pam_service` | `login` | PAM service that checks passwords. See [PAM service](#pam-service). |

Example:

```yaml
web:
  bind: "0.0.0.0"
  port: 8443
  session_idle_s: 1800
```

After you change the file, restart the service: `sudo systemctl restart saig-jobw`.

## Security

Logging out or session expiry closes that user's terminals and log streams.

## TLS certificate

The browser connects over HTTPS. The installer makes a self-signed certificate for the server's name and IP addresses, if the files at `tls_cert` and `tls_key` do not exist. It never overwrites a certificate that is already there.

Browsers warn about a self-signed certificate. Users can accept the warning. To remove it, use a certificate your organization trusts:

1. Put the certificate at `tls_cert` and its private key at `tls_key`. Any path works if you set it in the config.
2. Make the key readable only by root: `sudo chmod 600 <tls_key>`.
3. Restart: `sudo systemctl restart saig-jobw`.

The self-signed certificate lists the server's name and IPs at install time. If the IP changes, make a new certificate.

## Port and firewall

Open the port so users can reach it. On a server that uses `ufw`:

```bash
sudo ufw allow 8443/tcp
```

To use another port, set `web.port` and restart the service. Then open that port instead.

## Service commands

| Task | Command |
|---|---|
| Check it is running | `systemctl status saig-jobw --no-pager` |
| Restart after a config change | `sudo systemctl restart saig-jobw` |
| Stop it | `sudo systemctl stop saig-jobw` |
| Read the last 100 log lines | `journalctl -u saig-jobw -n 100 --no-pager` |
| Follow the log live | `journalctl -u saig-jobw -f` |

The web service needs the job daemon. Check it too: `systemctl status saig-jobd --no-pager`.

## PAM service

Passwords are checked by PAM, the Linux login system. `pam_service` picks which PAM rules to use. The default `login` uses the file `/etc/pam.d/login`. To use the rules that SSH uses, set `pam_service: sshd`. Only change it if you know your PAM setup.

## Troubleshooting

| Problem | What to do |
|---|---|
| The browser says the certificate is not trusted | The certificate is self-signed. Accept the warning, or install a trusted certificate. See [TLS certificate](#tls-certificate). |
| Login fails with the right password | Use the Linux user name, not an email or other name. Check `ls /etc/pam.d/login` exists, or the `pam_service` you set. Read the log: `journalctl -u saig-jobw -n 50 --no-pager`. |
| Login says too many tries | Wait for `login_window_s` to pass, then try again. |
| The page shows error 502 `daemon_down` | The job daemon is not running. Run `systemctl status saig-jobd --no-pager`, then `sudo systemctl restart saig-jobd`. |
| The page does not open at all | Run `systemctl status saig-jobw --no-pager` and read the log. Check the port is open in the firewall. |
| Changes in the config do nothing | Restart the service: `sudo systemctl restart saig-jobw`. |

## Work on the UI against a real server

Run the UI on your own computer while it talks to a real server. The dev server sends `/api` and `/ws` to that server, so you log in with your normal Linux account there.

```bash
cd ui
cp .env.example .env.local   # then set SAIG_API_URL
bun install
bun run dev                  # open http://localhost:5173
bun run format               # Prettier; format:check in CI
```

Python code uses ruff (same 120 width):

```bash
uv run ruff format .
uv run ruff check .
```

| Variable | What it does | Default |
|---|---|---|
| `SAIG_API_URL` | Server to send `/api` and `/ws` to | `https://127.0.0.1:8443` |
| `SAIG_API_INSECURE` | `1` accepts a self-signed certificate | Off for remote servers, on for the local default |

You can also set them for one run: `SAIG_API_URL=https://gpu-box:8443 SAIG_API_INSECURE=1 bun run dev`.
