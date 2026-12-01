#!/usr/bin/env bash
# Install saig-job for every user on this machine. Run from the project folder: sudo ./install.sh [--yes]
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
PYTHON="${PYTHON:-python3}"
GPU_LOCK_FILE="${GPU_LOCK_FILE:-/etc/modprobe.d/saig-job-gpu.conf}"
GPU_LOCK_OPTIONS='options nvidia NVreg_DeviceFileUID=0 NVreg_DeviceFileGID=0 NVreg_DeviceFileMode=0600'
SAIG_GPU_LOCK="${SAIG_GPU_LOCK:-1}"
ASSUME_YES=0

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

copy_app() {
    log "Copying project to $APP_DIR"
    rm -rf "$APP_DIR"
    install -d "$APP_DIR"
    cp -r "$SRC_DIR"/. "$APP_DIR"/
    rm -rf "$APP_DIR/.venv" "$APP_DIR/.git" "$APP_DIR/.pytest_cache"
}

build_venv() {
    log "Building Python environment in $APP_DIR/.venv (using $PYTHON)"
    "$PYTHON" -m venv "$APP_DIR/.venv"
    "$APP_DIR/.venv/bin/pip" install -q --upgrade pip
    "$APP_DIR/.venv/bin/pip" install -q "$APP_DIR"
}

link_commands() {
    log "Linking saig-job and saig-jobd into /usr/local/bin"
    ln -sf "$APP_DIR/.venv/bin/saig-job" /usr/local/bin/saig-job
    ln -sf "$APP_DIR/.venv/bin/saig-jobd" /usr/local/bin/saig-jobd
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
}

install_profile() {
    log "Telling every user where the config is ($PROFILE_FILE)"
    printf 'export SAIG_JOB_CONFIG=%s\n' "$CONFIG_FILE" > "$PROFILE_FILE"
    chmod 644 "$PROFILE_FILE"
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
    printf '\nDone. Check the daemon:  systemctl status saig-jobd --no-pager\n'
    printf 'Open a new login shell, then try:  saig-job --help\n'
}

# ============================
# Entry point
# ============================
main() {
    if [[ "${1:-}" == "--yes" ]]; then
        ASSUME_YES=1
    fi
    require_root
    copy_app
    build_venv
    link_commands
    install_config
    install_profile
    install_service
    install_gpu_lock
    print_next
}

main "$@"
