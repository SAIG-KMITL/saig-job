#!/usr/bin/env bash
# Install saig-job for every user on this machine. Run from the project folder: sudo ./install.sh [--yes] [--wait-idle]
set -euo pipefail

# ============================
# Config
# ============================
SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
APP_DIR="${APP_DIR:-/opt/saig-job}"
CONFIG_DIR="${CONFIG_DIR:-/etc/saig-job}"
CONFIG_FILE="${CONFIG_FILE:-$CONFIG_DIR/config.yaml}"
PROFILE_FILE="${PROFILE_FILE:-/etc/profile.d/saig-job.sh}"
UNIT_FILE="${UNIT_FILE:-/etc/systemd/system/saig-jobd.service}"
WEB_UNIT_FILE="${WEB_UNIT_FILE:-/etc/systemd/system/saig-jobw.service}"
PYTHON="${PYTHON:-python3}"
GPU_LOCK_FILE="${GPU_LOCK_FILE:-/etc/modprobe.d/saig-job-gpu.conf}"
GPU_LOCK_OPTIONS='options nvidia NVreg_DeviceFileUID=0 NVreg_DeviceFileGID=0 NVreg_DeviceFileMode=0600'
SAIG_GPU_LOCK="${SAIG_GPU_LOCK:-1}"
WEB_BIND_DEFAULT="0.0.0.0"
WEB_PORT_DEFAULT="8443"
TLS_DAYS="825"
ASSUME_YES=0
WAIT_IDLE=0
IDLE_POLL_S="${IDLE_POLL_S:-60}"

# ============================
# Helpers
# ============================
log() { printf '==> %s\n' "$*"; }

require_root() {
    if [[ "$(id -u)" -ne 0 ]]; then
        printf 'Run with sudo: sudo %s\n' "$0" >&2
        exit 1
    fi
}

# Ask one question. Reads the terminal, so it works through sudo. --yes or no terminal uses the default.
ask() {
    local prompt="$1" default="$2" answer
    if [[ "$ASSUME_YES" -eq 1 || ! -t 0 ]]; then
        printf '%s\n' "$default"
        return
    fi
    read -r -p "$prompt [$default]: " answer </dev/tty
    printf '%s\n' "${answer:-$default}"
}

# Set one top-level key in the config file, keeping the rest of the file.
set_key() {
    local key="$1" value="$2"
    local escaped
    escaped="$(printf '%s' "$value" | sed -e 's/[\/&|]/\\&/g')"
    sed -i "s|^${key}:.*|${key}: ${escaped}|" "$CONFIG_FILE"
}

# Set one top-level key to a double-quoted YAML string, escaping \ and " in the value. "-" means empty (none).
set_yaml_string() {
    local key="$1" value="$2"
    [[ "$value" == "-" ]] && value=""
    value="${value//\\/\\\\}"
    value="${value//\"/\\\"}"
    set_key "$key" "\"$value\""
}

# Read the web settings (TLS paths, port) through the same loader the service uses, so defaults match.
read_web_settings() {
    "$APP_DIR/.venv/bin/python" -I -c '
import sys
from pathlib import Path
from saig_job.core.config import load_config
web = load_config(Path(sys.argv[1])).web
print(web.tls_cert, web.tls_key, web.port)
' "$CONFIG_FILE"
}

# A daemon restart fails running jobs, so wait until none run. Skipped on a first install.
wait_idle() {
    if [[ -x "$APP_DIR/.venv/bin/python" && -f "$CONFIG_FILE" ]]; then
        # New code with the installed packages; -B writes no root-owned cache into the checkout.
        (cd "$SRC_DIR" && "$APP_DIR/.venv/bin/python" -B -m utils.wait_idle "$CONFIG_FILE" --poll "$IDLE_POLL_S")
    fi
}

copy_app() {
    log "Copying project to $APP_DIR"
    rm -rf "$APP_DIR"
    install -d "$APP_DIR"
    cp -r "$SRC_DIR"/. "$APP_DIR"/
    rm -rf "$APP_DIR/.venv" "$APP_DIR/.git" "$APP_DIR/.pytest_cache" "$APP_DIR/ui/node_modules"
}

# The web UI is built once here, before copy_app, so the installed app has its static files.
find_bun() {
    if command -v bun >/dev/null 2>&1; then
        command -v bun
        return
    fi
    if [[ -n "${SUDO_USER:-}" ]]; then
        local home
        home="$(getent passwd "$SUDO_USER" | cut -d: -f6)"
        if [[ -x "$home/.bun/bin/bun" ]]; then
            printf '%s\n' "$home/.bun/bin/bun"
        fi
    fi
}

# Builds as the user who ran sudo, so ui/node_modules is not owned by root.
run_bun() {
    local bun="$1"
    shift
    if [[ -n "${SUDO_USER:-}" ]]; then
        sudo -u "$SUDO_USER" env "PATH=$(dirname "$bun"):$PATH" "$bun" "$@"
    else
        "$bun" "$@"
    fi
}

build_ui() {
    local prebuilt="$SRC_DIR/saig_job/web/static/index.html"
    local bun
    bun="$(find_bun)"
    if [[ -n "$bun" ]]; then
        log "Building the web UI with $bun"
        (cd "$SRC_DIR/ui" && run_bun "$bun" install --frozen-lockfile && run_bun "$bun" run build)
        return
    fi
    if [[ -f "$prebuilt" ]]; then
        log "bun not found, using the web UI that is already built (it may be older than the code)"
        return
    fi
    printf 'bun is needed to build the web UI. Install it from https://bun.sh and run this again.\n' >&2
    exit 1
}

build_venv() {
    log "Building Python environment in $APP_DIR/.venv (using $PYTHON)"
    "$PYTHON" -m venv "$APP_DIR/.venv"
    "$APP_DIR/.venv/bin/pip" install -q --upgrade pip
    "$APP_DIR/.venv/bin/pip" install -q "$APP_DIR"
}

link_commands() {
    log "Linking saig-job, saig-jobd and saig-jobw into /usr/local/bin"
    ln -sf "$APP_DIR/.venv/bin/saig-job" /usr/local/bin/saig-job
    ln -sf "$APP_DIR/.venv/bin/saig-jobd" /usr/local/bin/saig-jobd
    ln -sf "$APP_DIR/.venv/bin/saig-jobw" /usr/local/bin/saig-jobw
}

install_config() {
    install -d "$CONFIG_DIR"
    if [[ -f "$CONFIG_FILE" ]]; then
        log "Keeping existing $CONFIG_FILE"
        return
    fi
    log "Setting up $CONFIG_FILE for this machine"
    install -m 644 "$APP_DIR/config.yaml" "$CONFIG_FILE"
    configure_machine
}

# Questions that differ between machines. Each answer is written into the config.
configure_machine() {
    set_key state_dir "$(ask 'Folder for queue state' '/srv/saig-data/state')"
    set_key jobs_root "$(ask 'Folder for user job folders' '/srv/saig-data/jobs')"
    set_key gpu_total_gb "$(ask 'GPU memory in GB' '32.0')"
    set_key gpu_backend "$(ask 'GPU check (nvidia-smi or fake for testing)' 'nvidia-smi')"
    set_yaml_string on_busy_cmd "$(ask 'Command when the GPU is busy, e.g. stop inference (- for none)' 'docker stop basalt')"
    set_yaml_string on_free_cmd "$(ask 'Command when the GPU is free again, e.g. start inference (- for none)' 'docker start basalt')"
    set_yaml_string inference_health_cmd "$(ask 'Command that checks inference is healthy (- for none)' 'curl -fsS http://127.0.0.1:8081/health')"
    set_key runner_backend "$(ask 'Job runner (docker or fake)' 'docker')"
    sed -i "s|^  image:.*|  image: $(ask 'Default Docker image for jobs (must include python3 and a C compiler)' 'python:3.12')|" "$CONFIG_FILE"
    set_key admins "[$(ask 'Admin Linux users, comma separated (may be empty)' '')]"
    write_web_block "$(ask 'Web UI address (0.0.0.0 = all network addresses)' "$WEB_BIND_DEFAULT")" \
        "$(ask 'Web UI port' "$WEB_PORT_DEFAULT")"
}

# Appends the web: block. Only called for a new config file, so no web: key exists yet.
write_web_block() {
    local bind="$1" port="$2"
    if [[ ! "$port" =~ ^[0-9]+$ ]]; then
        printf 'Web UI port must be a number, got: %s\n' "$port" >&2
        exit 1
    fi
    printf '\nweb:\n  bind: "%s"\n  port: %s\n' "$bind" "$port" >> "$CONFIG_FILE"
}

install_profile() {
    log "Telling every user where the config is ($PROFILE_FILE)"
    printf 'export SAIG_JOB_CONFIG=%s\n' "$CONFIG_FILE" > "$PROFILE_FILE"
    chmod 644 "$PROFILE_FILE"
}

# Makes a self-signed certificate only when the configured files are missing. Existing files are never overwritten.
install_tls() {
    local settings cert key port
    settings="$(read_web_settings)"
    read -r cert key port <<< "$settings"
    if [[ -f "$cert" && -f "$key" ]]; then
        log "Keeping existing TLS certificate $cert"
        return
    fi
    if [[ -e "$cert" || -e "$key" ]]; then
        printf 'Only one of these exists: %s, %s. Fix or remove it, then run again.\n' "$cert" "$key" >&2
        exit 1
    fi
    make_self_signed_cert "$cert" "$key"
}

# Not every hostname supports -I, so fall back to ip.
host_ips() {
    hostname -I 2>/dev/null && return
    ip -o addr show scope global 2>/dev/null | awk '{split($4, a, "/"); print a[1]}'
}

make_self_signed_cert() {
    local cert="$1" key="$2" host san ip
    host="$(hostname)"
    san="DNS:$host"
    for ip in $(host_ips); do
        san="$san,IP:$ip"
    done
    log "Making a self-signed TLS certificate for $host ($cert)"
    install -d -m 700 "$(dirname "$cert")" "$(dirname "$key")"
    (
        umask 077
        openssl req -x509 -newkey rsa:3072 -nodes \
            -keyout "$key" -out "$cert" -days "$TLS_DAYS" \
            -subj "/CN=$host" -addext "subjectAltName=$san"
    )
    chmod 600 "$key"
    chmod 644 "$cert"
}

install_service() {
    log "Installing service $UNIT_FILE"
    cat > "$UNIT_FILE" <<EOF
[Unit]
Description=saig-job GPU job daemon
After=network-online.target docker.service
Wants=docker.service

[Service]
Type=simple
ExecStart=/usr/local/bin/saig-jobd --config $CONFIG_FILE
Restart=on-failure
User=root

[Install]
WantedBy=multi-user.target
EOF
    systemctl daemon-reload
    systemctl enable saig-jobd >/dev/null
    systemctl restart saig-jobd
}

# Runs as root so login (PAM) and per-user workers (setuid) work. NoNewPrivileges must stay off for setuid.
install_web_service() {
    log "Installing service $WEB_UNIT_FILE"
    cat > "$WEB_UNIT_FILE" <<EOF
[Unit]
Description=saig-job web UI
After=saig-jobd.service network-online.target
Wants=saig-jobd.service

[Service]
Type=simple
ExecStart=/usr/local/bin/saig-jobw --config $CONFIG_FILE
Restart=on-failure
User=root
NoNewPrivileges=no
ProtectSystem=full
PrivateTmp=no

[Install]
WantedBy=multi-user.target
EOF
    systemctl daemon-reload
    systemctl enable saig-jobw >/dev/null
    systemctl restart saig-jobw
}

# Device files become root-only, so users reach the GPU only through jobs run by the root daemon.
install_gpu_lock() {
    if [[ "$SAIG_GPU_LOCK" == "0" ]]; then
        log "Skipping GPU lock (SAIG_GPU_LOCK=0)"
        return
    fi
    log "Locking GPU device files to root ($GPU_LOCK_FILE)"
    install -d "$(dirname "$GPU_LOCK_FILE")"
    printf '%s\n' "$GPU_LOCK_OPTIONS" > "$GPU_LOCK_FILE"
    chmod 644 "$GPU_LOCK_FILE"

    local members user
    members="$(getent group docker | cut -d: -f4 || true)"
    if [[ -n "$members" ]]; then
        printf 'WARNING: these users are in the docker group and can still reach the GPU (and root) through docker:\n' >&2
        IFS=',' read -ra users <<< "$members"
        for user in "${users[@]}"; do
            printf '  %s  (remove with: gpasswd -d %s docker)\n' "$user" "$user" >&2
        done
    fi

    printf 'Reboot, or reload the nvidia module, for the GPU lock to apply.\n'
    printf 'Check with: ls -l /dev/nvidia*  (should show crw------- root root)\n'
}

print_next() {
    local settings port url
    settings="$(read_web_settings)"
    port="$(awk '{print $3}' <<< "$settings")"
    url="https://$(hostname):$port"
    printf '\nDone. Open the web UI:  %s\n' "$url"
    printf 'The browser warns about the certificate if it is self-signed. Accept it, or replace the cert and key files set in the config (web.tls_cert, web.tls_key).\n'
    printf 'Check the daemon:  systemctl status saig-jobd --no-pager\n'
    printf 'Open a new login shell, then try:  saig-job --help\n'
}

# ============================
# Entry point
# ============================
main() {
    local arg
    for arg in "$@"; do
        case "$arg" in
            --yes) ASSUME_YES=1 ;;
            --wait-idle) WAIT_IDLE=1 ;;
            *) printf 'Unknown option: %s\n' "$arg" >&2; exit 1 ;;
        esac
    done
    require_root
    build_ui
    if [[ "$WAIT_IDLE" -eq 1 ]]; then
        wait_idle
    fi
    copy_app
    build_venv
    link_commands
    install_config
    install_profile
    install_tls
    install_service
    install_web_service
    install_gpu_lock
    print_next
}

main "$@"
