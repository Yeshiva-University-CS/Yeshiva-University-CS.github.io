#!/bin/sh
set -eu
(set -o pipefail) 2>/dev/null && set -o pipefail

RUNTIME_ROOT="${XDG_DATA_HOME:-$HOME/.local/share}/dsvc"
SRC_DIR="$RUNTIME_ROOT/src"
RUNTIME_BIN_DIR="$RUNTIME_ROOT/bin"
if [ -w /usr/local/bin ]; then
  BIN_DIR="/usr/local/bin"
else
  BIN_DIR="$HOME/.local/bin"
fi
CONFIG_DIR="$HOME/.dsv_client"
CONFIG_FILE="$CONFIG_DIR/config.json"
RAW_BASE_URL="https://raw.githubusercontent.com/S26-Distributed-Capstone/DSVClient/main"
DSVC_PATH_MARKER="# Added by dsvc installer"
USER_LOCAL_BIN="$HOME/.local/bin"

cfg_read_source=""
cfg_prompt_out="/dev/stderr"

trim_whitespace() {
  printf '%s' "$1" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//'
}

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Error: required command '$1' is not installed." >&2
    exit 1
  fi
}

prompt_and_read() {
  _prompt="$1"
  _resultvar="$2"
  _value=""
  printf "%s" "$_prompt" >"$cfg_prompt_out"
  if [ "$cfg_read_source" = "tty" ]; then
    if ! IFS= read -r _value < /dev/tty; then
      _value=""
    fi
  elif ! IFS= read -r _value; then
    _value=""
  fi
  eval "$_resultvar=\$_value"
}

download_python_sources() {
  mkdir -p "$SRC_DIR"
  for file in cli.py client.py config.py; do
    curl -fsSL "${RAW_BASE_URL}/${file}" -o "${SRC_DIR}/${file}"
  done
}

bin_dir_on_path() {
  case ":$PATH:" in
    *":$1:"*) return 0 ;;
    *) return 1 ;;
  esac
}

rc_configures_local_bin() {
  _rc="$1"
  [ -f "$_rc" ] || return 1
  if grep -q "$DSVC_PATH_MARKER" "$_rc" 2>/dev/null; then
    return 0
  fi
  if grep -v '^[[:space:]]*#' "$_rc" 2>/dev/null | grep -q '\.local/bin'; then
    return 0
  fi
  return 1
}

shell_rc_for_path() {
  case "${SHELL-}" in
    */zsh|zsh) printf '%s\n' "$HOME/.zshrc" ;;
    */bash|bash)
      if [ -f "$HOME/.bashrc" ]; then
        printf '%s\n' "$HOME/.bashrc"
      elif [ -f "$HOME/.bash_profile" ]; then
        printf '%s\n' "$HOME/.bash_profile"
      else
        printf '%s\n' "$HOME/.bashrc"
      fi
      ;;
    *) printf '%s\n' "$HOME/.profile" ;;
  esac
}

append_local_bin_to_rc() {
  _rc="$1"
  _rc_dir=$(dirname "$_rc")
  mkdir -p "$_rc_dir"
  {
    echo ""
    echo "$DSVC_PATH_MARKER"
    echo 'export PATH="$HOME/.local/bin:$PATH"'
  } >> "$_rc"
}

ensure_local_bin_path() {
  _rc=""

  [ "$BIN_DIR" = "$USER_LOCAL_BIN" ] || return 0

  _rc=$(shell_rc_for_path)

  if rc_configures_local_bin "$_rc"; then
    if ! bin_dir_on_path "$BIN_DIR"; then
      echo "Note: $BIN_DIR is configured in $_rc but not in this shell's PATH."
      echo "Run: . $_rc"
    fi
    return 0
  fi

  append_local_bin_to_rc "$_rc"
  echo "Added $BIN_DIR to PATH in $_rc"
  if bin_dir_on_path "$BIN_DIR"; then
    echo "Open a new terminal to use 'dsvc' in future sessions."
  else
    echo "Run: . $_rc"
  fi
}

configure_client() {
  default_base_url="http://localhost:8080"
  existing_base_url=""
  existing_username=""
  entered_base_url=""
  entered_username=""
  entered_username_trimmed=""
  cfg_has_prompt_tty=0

  # When installer is piped (curl | sh), stdin is not interactive.
  # Use the controlling terminal directly if available.
  if [ -t 0 ]; then
    cfg_has_prompt_tty=1
    cfg_read_source="stdin"
  elif [ -e /dev/tty ] && { printf '' > /dev/tty; } 2>/dev/null; then
    cfg_has_prompt_tty=1
    cfg_read_source="tty"
    cfg_prompt_out="/dev/tty"
  fi

  if [ "$cfg_has_prompt_tty" -eq 0 ]; then
    echo "No interactive terminal detected."
    echo "Please run install again in an interactive terminal."
    exit 1
  fi

  if [ -f "$CONFIG_FILE" ]; then
    IFS= read -r existing_base_url existing_username <<EOF
$(python3 - <<'PY' "$CONFIG_FILE"
import json
import pathlib
import sys

config_file = pathlib.Path(sys.argv[1])
try:
    data = json.loads(config_file.read_text(encoding="utf-8"))
except Exception:
    data = {}
base_url = str(data.get("base_url", "")).strip()
username = str(data.get("username", "")).strip()
print(base_url, username)
PY
)
EOF
  fi

  entered_base_url="$existing_base_url"
  entered_username="$existing_username"

  placeholder="$default_base_url"
  if [ -n "$existing_base_url" ]; then
    placeholder="$existing_base_url"
  fi

  prompt_and_read "Server URL [${placeholder}]: " entered_base_url

  if [ -z "$entered_base_url" ]; then
    entered_base_url="$placeholder"
  fi
  entered_base_url=$(printf '%s' "$entered_base_url" | sed 's#/*$##')
  entered_base_url=$(trim_whitespace "$entered_base_url")

  username_placeholder="${existing_username:-}"
  while :; do
    if [ -n "$username_placeholder" ]; then
      prompt_and_read "Username [${username_placeholder}]: " entered_username
    else
      prompt_and_read "Username: " entered_username
    fi

    if [ -z "$entered_username" ]; then
      entered_username="$username_placeholder"
    fi
    entered_username_trimmed=$(trim_whitespace "$entered_username")
    if [ -n "$entered_username_trimmed" ]; then
      entered_username="$entered_username_trimmed"
      break
    fi

    echo "Username cannot be blank."
    username_placeholder=""
  done

  entered_username_trimmed=$(trim_whitespace "${entered_username:-}")
  entered_username="$entered_username_trimmed"

  mkdir -p "$CONFIG_DIR"
  python3 - <<'PY' "$CONFIG_FILE" "$entered_base_url" "$entered_username"
import json
import pathlib
import sys

config_file = pathlib.Path(sys.argv[1])
base_url = sys.argv[2].strip() or "http://localhost:8080"
username = sys.argv[3].strip()
config = {
    "base_url": base_url.rstrip("/"),
    "username": username,
}
config_file.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
PY
}

main() {
  require_cmd curl
  require_cmd python3

  mkdir -p "$RUNTIME_ROOT"
  rm -rf "$SRC_DIR"
  download_python_sources

  if [ ! -f "$SRC_DIR/cli.py" ] || [ ! -f "$SRC_DIR/client.py" ] || [ ! -f "$SRC_DIR/config.py" ]; then
    echo "Error: downloaded source does not contain expected Python client files." >&2
    echo "Unable to fetch expected sources from GitHub." >&2
    exit 1
  fi

  mkdir -p "$RUNTIME_BIN_DIR"
  cat > "$RUNTIME_BIN_DIR/dsvc" <<EOF
#!/bin/sh
exec python3 "$SRC_DIR/cli.py" "\$@"
EOF
  chmod +x "$RUNTIME_BIN_DIR/dsvc"

  mkdir -p "$BIN_DIR"
  ln -sfn "$RUNTIME_BIN_DIR/dsvc" "$BIN_DIR/dsvc"

  echo "Configure DSV client:"
  configure_client

  echo
  echo "Installed dsvc to $BIN_DIR/dsvc"
  if [ "$BIN_DIR" = "/usr/local/bin" ]; then
    echo "Command is available system-wide as 'dsvc'."
  else
    ensure_local_bin_path
  fi
  echo "Run: dsvc --help"
}

if [ "${DSVC_INSTALL_PATH_TEST:-}" = 1 ]; then
  BIN_DIR="$USER_LOCAL_BIN"
  ensure_local_bin_path
  exit 0
fi

main "$@"
