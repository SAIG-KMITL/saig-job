#!/usr/bin/env bash
# Install saig-job for every user on this machine. Run from the project folder: sudo ./install.sh
set -euo pipefail

# ============================
# Config
# ============================
readonly SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
readonly APP_DIR=/opt/saig-job
readonly CONFIG_DIR=/etc/saig-job
readonly CONFIG_FILE="$CONFIG_DIR/config.yaml"
readonly PROFILE_FILE=/etc/profile.d/saig-job.sh
readonly UNIT_FILE=/etc/systemd/system/saig-jobd.service
readonly PYTHON="${PYTHON:-python3}"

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

copy_app() {
    log "Copying project to $APP_DIR"
    rm -rf "$APP_DIR"
    install -d "$APP_DIR"
    cp -r "$SRC_DIR"/. "$APP_DIR"/
    rm -rf "$APP_DIR/.venv" "$APP_DIR/.git" "$APP_DIR/.pytest_cache"
}

build_venv() {
    log "Building Python environment in $APP_DIR/.venv"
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
    else
        log "Writing $CONFIG_FILE (edit it for this machine)"
        install -m 644 "$APP_DIR/config.yaml" "$CONFIG_FILE"
    fi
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

print_next() {
    printf '\nDone. Check the daemon:  systemctl status saig-jobd --no-pager\n'
    printf 'Open a new login shell, then try:  saig-job --help\n'
}

# ============================
# Entry point
# ============================
main() {
    require_root
    copy_app
    build_venv
    link_commands
    install_config
    install_profile
    install_service
    print_next
}

main "$@"
