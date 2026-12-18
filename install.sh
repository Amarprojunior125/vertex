#!/usr/bin/env bash
# One-command installer for the Vertex LCD toolkit on Raspberry Pi OS.
# Installs all LCD apps, Vertex, Fennec files, systemd units and helpers,
# then enables the LCD launcher.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DISPLAY_TYPE="${VERTEX_DISPLAY:-ST7735_128}"
SKIP_APT=0
SKIP_PWNAGOTCHI=0
OLD_HOME="/home/amarpi"

step() { printf "\e[1;34m[STEP]\e[0m %s\n" "$*"; }
info() { printf "\e[1;32m[INFO]\e[0m %s\n" "$*"; }
warn() { printf "\e[1;33m[WARN]\e[0m %s\n" "$*"; }
fail() { printf "\e[1;31m[FAIL]\e[0m %s\n" "$*" >&2; exit 1; }

usage() {
  cat <<'EOF'
Usage: sudo bash install.sh [options]

Options:
  --display TYPE       LCD type: ST7735_128 (default), ST7789_240, CARDPUTER_320
  --skip-apt           Do not install APT packages.
  --skip-pwnagotchi    Do not install Pwnagotchi if it is missing.
  -h, --help           Show this help.

Environment:
  VERTEX_DISPLAY       Same as --display.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --display)
      [[ $# -ge 2 ]] || fail "--display needs a value"
      DISPLAY_TYPE="$2"
      shift 2
      ;;
    --display=*)
      DISPLAY_TYPE="${1#*=}"
      shift
      ;;
    --skip-apt)
      SKIP_APT=1
      shift
      ;;
    --skip-pwnagotchi)
      SKIP_PWNAGOTCHI=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      fail "Unknown option: $1"
      ;;
  esac
done

case "$DISPLAY_TYPE" in
  ST7735_128|ST7789_240|CARDPUTER_320) ;;
  *) fail "Unknown display type: $DISPLAY_TYPE" ;;
esac

[[ ${EUID:-$(id -u)} -eq 0 ]] || fail "Run this installer as root: sudo bash $0"

[[ -f "$REPO_DIR/vertex/install_vertex.sh" ]] || fail "Run this script from the Vertex repo root."
[[ -f "$REPO_DIR/lcdhat/launcher.py" ]] || fail "Run this script from the Vertex repo root."
[[ -f "$REPO_DIR/pwncfg/lcd-launcher.service" ]] || fail "Run this script from the Vertex repo root."

# Find the normal login user. The LCD apps use that user's home for paths
# such as /home/amarpi/lcdhat.
APP_USER="${SUDO_USER:-}"
if [[ -z "$APP_USER" || "$APP_USER" == "root" ]]; then
  APP_USER="$(stat -c '%U' "$REPO_DIR" 2>/dev/null || true)"
fi
if [[ -z "$APP_USER" || "$APP_USER" == "root" ]]; then
  if id amarpi >/dev/null 2>&1; then
    APP_USER="amarpi"
  elif id pi >/dev/null 2>&1; then
    APP_USER="pi"
  else
    APP_USER="root"
  fi
fi
APP_HOME="$(getent passwd "$APP_USER" 2>/dev/null | cut -d: -f6 || true)"
[[ -n "$APP_HOME" ]] || APP_HOME="/home/$APP_USER"
APP_GROUP="$(id -gn "$APP_USER" 2>/dev/null || echo "$APP_USER")"
info "Install user: $APP_USER (home: $APP_HOME)"
info "Display type: $DISPLAY_TYPE"

# Rewrite old Pi paths in installed copies when the user home is different.
rewrite_home() {
  local path
  [[ "$APP_HOME" == "$OLD_HOME" ]] && return 0
  for path in "$@"; do
    [[ -f "$path" ]] && sed -i "s|$OLD_HOME|$APP_HOME|g" "$path"
  done
}

# ───── 1. Base packages ───────────────────────────────────────
if [[ $SKIP_APT -eq 0 ]]; then
  step "Installing base packages ..."
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq || warn "APT update reported errors; continuing with cached lists."
  BASE_PACKAGES=(
    python3 python3-pip python3-venv python3-dev
    python3-pil python3-numpy python3-spidev python3-rpi.gpio
    python3-scapy python3-paramiko python3-requests
    python3-evdev python3-pyudev python3-serial
    tcpdump bettercap git curl ca-certificates fonts-dejavu-core
  )
  apt-get install -y --no-install-recommends "${BASE_PACKAGES[@]}" \
    || fail "Base package install failed."

  # Build headers are optional. They can conflict with newer Pi OS runtime
  # packages, and the toolkit can run without them.
  BUILD_PACKAGES=(
    build-essential libffi-dev libssl-dev libdbus-1-dev libglib2.0-dev python3-dbus
  )
  apt-get install -y --no-install-recommends "${BUILD_PACKAGES[@]}" \
    || warn "Some optional build packages could not be installed; continuing."
else
  info "Skipping base package install (--skip-apt)."
fi

# ───── 2. LCD apps ────────────────────────────────────────────
step "Installing LCD apps in $APP_HOME ..."
install -d -m 0755 "$APP_HOME/lcdhat" "$APP_HOME/badusb/scripts" "$APP_HOME/pentest"
cp -a "$REPO_DIR/lcdhat/." "$APP_HOME/lcdhat/"
cp -a "$REPO_DIR/badusb/scripts/." "$APP_HOME/badusb/scripts/"
cp -a "$REPO_DIR/pentest/." "$APP_HOME/pentest/"

if [[ "$APP_HOME" != "$OLD_HOME" ]]; then
  while IFS= read -r -d '' f; do
    rewrite_home "$f"
  done < <(find "$APP_HOME/lcdhat" "$APP_HOME/pentest" -type f \
    \( -name '*.py' -o -name '*.sh' \) -print0)
fi

install -d -m 0755 "$APP_HOME/ethernet_loot" "$APP_HOME/pentest/loot" "$APP_HOME/nmap_loot"
chmod +x "$APP_HOME/lcdhat/"*.sh "$APP_HOME/pentest/penkit.py" 2>/dev/null || true
if [[ "$APP_USER" != "root" ]]; then
  chown -R "$APP_USER:$APP_GROUP" "$APP_HOME/lcdhat" "$APP_HOME/badusb/scripts"
  chown "$APP_USER:$APP_GROUP" "$APP_HOME/pentest/penkit.py" "$APP_HOME/pentest/README.md" 2>/dev/null || true
fi

# ───── 3. Copy Vertex to /root/vertex ─────────────────────────
step "Copying Vertex to /root/vertex ..."
install -d -m 0755 /root/vertex
TAR_EXCLUDES=(
  --exclude='./loot'
  --exclude='./DNSSpoof/captures'
  --exclude='./Responder/certs'
  --exclude='./.webui_token'
  --exclude='./.webui_session_secret'
  --exclude='./.webui_auth.json'
  --exclude='./discord_webhook.txt'
  --exclude='./wifi/profiles'
  --exclude='./wifi/*.log'
  --exclude='*.log'
  --exclude='__pycache__'
  --exclude='*.pyc'
  --exclude='*.bak*'
)
if [[ -f /root/vertex/gui_conf.json ]]; then
  TAR_EXCLUDES+=(--exclude='./gui_conf.json')
fi
tar -C "$REPO_DIR/vertex" "${TAR_EXCLUDES[@]}" -cf - . | tar -C /root/vertex -xf -
chmod +x /root/vertex/install_vertex.sh 2>/dev/null || true

# ───── 4. Systemd units and helpers ───────────────────────────
step "Installing systemd units ..."
install -d -m 0755 /etc/systemd/system
for unit in "$REPO_DIR"/pwncfg/*.service; do
  dest="/etc/systemd/system/$(basename "$unit")"
  sed "s|$OLD_HOME|$APP_HOME|g" "$unit" > "$dest"
  chmod 0644 "$dest"
done

step "Installing helper scripts ..."
install -d -m 0755 /usr/local/sbin
install -m 0755 "$REPO_DIR/pwncfg/bettercap-launcher" /usr/bin/bettercap-launcher
install -m 0755 "$REPO_DIR/pwncfg/pwnagotchi-launcher" /usr/bin/pwnagotchi-launcher
install -m 0755 "$REPO_DIR/pwncfg/fennec-to-launcher.sh" /usr/local/sbin/fennec-to-launcher.sh
install -m 0755 "$REPO_DIR/pwncfg/pwn-monstart" /usr/local/sbin/pwn-monstart
install -m 0755 "$REPO_DIR/pwncfg/pwn-monstop" /usr/local/sbin/pwn-monstop
install -m 0755 "$REPO_DIR/pwncfg/vertex-caddy-autoconfig.sh" /usr/local/sbin/vertex-caddy-autoconfig.sh
install -m 0755 "$REPO_DIR/pwncfg/vertex-pin-wifi.sh" /usr/local/sbin/vertex-pin-wifi.sh

# ───── 5. Vertex installer ────────────────────────────────────
step "Running Vertex installer ..."
( cd /root/vertex && bash ./install_vertex.sh --display "$DISPLAY_TYPE" )

# ───── 6. Pwnagotchi and Fennec ───────────────────────────────
PWN_SRC=/opt/pwnagotchi
PWN_VENV=/opt/.pwn
PWN_PKG="$PWN_SRC/pwnagotchi"

ensure_pwnagotchi() {
  if [[ ! -d "$PWN_PKG" ]]; then
    if [[ -e "$PWN_SRC" ]]; then
      warn "$PWN_SRC exists but does not contain the Pwnagotchi package."
      return 1
    fi
    step "Installing Pwnagotchi source ..."
    if ! git clone --branch v2.9.5.8 --depth 1 \
      https://github.com/jayofelony/pwnagotchi.git "$PWN_SRC"; then
      warn "Could not clone Pwnagotchi. Fennec will not start until it is installed."
      return 1
    fi
  fi

  if [[ ! -x "$PWN_VENV/bin/pwnagotchi" ]]; then
    step "Creating Pwnagotchi virtual environment ..."
    if [[ ! -x "$PWN_VENV/bin/python" ]]; then
      if ! python3 -m venv --system-site-packages "$PWN_VENV"; then
        warn "Could not create Pwnagotchi venv. Fennec will not start."
        return 1
      fi
    fi
    "$PWN_VENV/bin/pip" install --upgrade pip wheel setuptools >/dev/null 2>&1 \
      || warn "Pip upgrade failed; continuing."
    if ! "$PWN_VENV/bin/pip" install -e "$PWN_SRC"; then
      warn "Pwnagotchi Python install failed. Fennec will not start."
      return 1
    fi
  fi
  return 0
}

if [[ $SKIP_PWNAGOTCHI -eq 0 ]]; then
  ensure_pwnagotchi || true
else
  info "Skipping Pwnagotchi install (--skip-pwnagotchi)."
fi

if [[ -d "$PWN_PKG/ui" ]]; then
  step "Installing Fennec UI files ..."
  install -d -m 0755 "$PWN_PKG/ui/hw" "$PWN_PKG/plugins/default"
  for f in colors.py components.py display.py faces.py fennec.py fonts.py state.py view.py; do
    install -m 0644 "$REPO_DIR/pwn/$f" "$PWN_PKG/ui/$f"
  done
  install -m 0644 "$REPO_DIR/pwn/lcdhat.py" "$PWN_PKG/ui/hw/lcdhat.py"
  install -m 0644 "$REPO_DIR/pwn/waveshare144lcd.py" "$PWN_PKG/ui/hw/waveshare144lcd.py"
  install -m 0644 "$REPO_DIR/pwn/waveshare144lcd.py" "$PWN_PKG/ui/hw/waveshare1in44lcd.py"
  install -m 0644 "$REPO_DIR/pwn/voice.py" "$PWN_PKG/voice.py"
  install -m 0644 "$REPO_DIR/pwn/fennec_buttons.py" \
    "$PWN_PKG/plugins/default/fennec_buttons.py"

  step "Configuring Pwnagotchi ..."
  install -d -m 0755 /etc/pwnagotchi/log /etc/pwnagotchi/handshakes
  if [[ ! -f /etc/pwnagotchi/default.toml && -f "$PWN_PKG/defaults.toml" ]]; then
    install -m 0644 "$PWN_PKG/defaults.toml" /etc/pwnagotchi/default.toml
  fi
  if [[ ! -f /etc/pwnagotchi/config.toml ]]; then
    sed "s/^name = .*/name = \"$(hostname)\"/" "$REPO_DIR/pwncfg/config.toml" \
      > /etc/pwnagotchi/config.toml
    chmod 0600 /etc/pwnagotchi/config.toml
    info "Created /etc/pwnagotchi/config.toml with hostname $(hostname)."
  else
    info "Keeping existing /etc/pwnagotchi/config.toml."
  fi
else
  warn "Pwnagotchi source not found at $PWN_PKG; skipped Fennec files."
fi

# ───── 7. Enable the launcher ─────────────────────────────────
if command -v systemctl >/dev/null 2>&1 && [[ -d /run/systemd/system ]]; then
  step "Enabling the LCD launcher ..."
  systemctl daemon-reload
  systemctl disable vertex.service >/dev/null 2>&1 || true
  systemctl stop vertex.service >/dev/null 2>&1 || true
  systemctl enable lcd-launcher.service
  systemctl restart lcd-launcher.service
  info "lcd-launcher.service is enabled and started."
else
  warn "systemd is not running; skipped service enable and start."
fi

step "Install finished."
info "A reboot is recommended: sudo reboot"
info "BadUSB OTG is off by default. Enable it with:"
info "  sudo $APP_HOME/lcdhat/badusb_enable.sh enable"
info "For BadUSB, power the Pi from GPIO 5V after the OTG reboot."
