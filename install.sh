#!/usr/bin/env bash
# Consecrates part-grimoire: installs it and all its dependencies, the familiar (Bambu Studio) included.
#
#   ./install.sh                 install everything (asks for sudo for the system packages)
#   ./install.sh --familiar flatpak   use the Flathub Bambu Studio, not the Docker image
#   ./install.sh --familiar skip      do not install Bambu Studio (no manifestation)
#   ./install.sh --anycubic flatpak   also install Anycubic Slicer Next (the familiar for Makeronline)
#   ./install.sh --no-system     do not install system packages
#   ./install.sh --no-glass      do not build the scrying glass (the camera window of part-grimoire gaze)
#   ./install.sh --dev           editable install with the test tools
#   ./install.sh --uninstall     remove the venv, the command link, and the settings
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PREFIX="${PART_GRIMOIRE_HOME:-$HOME/.local/share/part-grimoire}"
VENV="$PREFIX/venv"
BIN_DIR="${PART_GRIMOIRE_BIN:-$HOME/.local/bin}"
SETTINGS_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/part-grimoire"
BAMBU_IMAGE="ghcr.io/spikeon/bambu-studio-mcp:latest"
BAMBU_FLATPAK="com.bambulab.BambuStudio"
ANYCUBIC_FLATPAK="com.anycubic.AnycubicSlicer"
ANYCUBIC_REMOTE="https://develonrails.github.io/anycubic-slicer-next/anycubic-slicer-next.flatpakrepo"

familiar="auto"
anycubic="skip"
system=1
glass=1
dev=0
uninstall=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --familiar) familiar="${2:?--familiar needs docker, flatpak, or skip}"; shift 2 ;;
    --anycubic) anycubic="${2:?--anycubic needs flatpak or skip}"; shift 2 ;;
    --no-system) system=0; shift ;;
    --no-glass) glass=0; shift ;;
    --dev) dev=1; shift ;;
    --uninstall) uninstall=1; shift ;;
    -h|--help) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

say() { printf '\n==> %s\n' "$*"; }
have() { command -v "$1" >/dev/null 2>&1; }

if [[ $uninstall -eq 1 ]]; then
  say "Removing $VENV, $BIN_DIR/part-grimoire, $BIN_DIR/scrying-glass, and $SETTINGS_DIR"
  rm -rf "$VENV" "$SETTINGS_DIR"
  rm -f "$BIN_DIR/part-grimoire" "$BIN_DIR/scrying-glass" "$PREFIX/bin/scrying-glass"
  echo "System packages, Docker images, and Flatpak apps stay installed. Remove them with your package manager."
  exit 0
fi

pkg_manager() {
  if have apt-get; then echo apt
  elif have dnf; then echo dnf
  elif have pacman; then echo pacman
  elif have zypper; then echo zypper
  else echo none
  fi
}

install_packages() {
  local pm; pm="$(pkg_manager)"
  case "$pm" in
    apt) sudo apt-get update -qq && sudo apt-get install -y "$@" ;;
    dnf) sudo dnf install -y "$@" ;;
    pacman) sudo pacman -S --needed --noconfirm "$@" ;;
    zypper) sudo zypper --non-interactive install "$@" ;;
    *) echo "No known package manager. Install these packages yourself: $*" >&2; return 1 ;;
  esac
}

system_packages() {
  case "$(pkg_manager)" in
    apt) echo python3 python3-venv python3-dev git libegl1 libgl1 libglu1-mesa libxrender1 xvfb libcairo2-dev pkg-config ;;
    dnf) echo python3 python3-devel git mesa-libEGL mesa-libGL mesa-libGLU libXrender xorg-x11-server-Xvfb cairo-devel pkgconf ;;
    pacman) echo python git libglvnd mesa glu libxrender xorg-server-xvfb cairo pkgconf ;;
    zypper) echo python3 python3-devel git Mesa-libEGL1 Mesa-libGL1 libGLU1 libXrender1 xvfb-run cairo-devel pkg-config ;;
  esac
}

# The libraries that GPUI (the window toolkit of the scrying glass) links to.
glass_packages() {
  case "$(pkg_manager)" in
    apt) echo libxkbcommon-dev libxkbcommon-x11-dev libwayland-dev libvulkan-dev mesa-vulkan-drivers libfontconfig-dev libfreetype-dev libxcb1-dev ;;
    dnf) echo libxkbcommon-devel libxkbcommon-x11-devel wayland-devel vulkan-loader-devel mesa-vulkan-drivers fontconfig-devel freetype-devel libxcb-devel ;;
    pacman) echo libxkbcommon libxkbcommon-x11 wayland vulkan-icd-loader vulkan-mesa-layers fontconfig freetype2 libxcb ;;
    zypper) echo libxkbcommon-devel libxkbcommon-x11-devel wayland-devel vulkan-devel libvulkan_lvp fontconfig-devel freetype2-devel libxcb-devel ;;
  esac
}

if [[ $system -eq 1 ]]; then
  say "Installing the system packages: Python, git, OpenGL/EGL libraries, Xvfb, cairo"
  # shellcheck disable=SC2046
  install_packages $(system_packages)
  if [[ $glass -eq 1 ]]; then
    say "Installing the libraries of the scrying glass: xkbcommon, Wayland, Vulkan, fontconfig"
    # shellcheck disable=SC2046
    install_packages $(glass_packages)
  fi
fi

PYTHON="${PYTHON:-python3}"
"$PYTHON" - <<'EOF' || { echo "part-grimoire needs Python 3.11 or later" >&2; exit 1; }
import sys
sys.exit(0 if sys.version_info >= (3, 11) else 1)
EOF

say "Making the Python environment in $VENV"
mkdir -p "$PREFIX"
"$PYTHON" -m venv "$VENV"
"$VENV/bin/python" -m pip install --quiet --upgrade pip
extras="text,mcp"
# pycairo (text() in badcad sources) builds from source and needs the cairo headers
if ! pkg-config --exists cairo 2>/dev/null; then
  extras="mcp"
  echo "No cairo headers: text() in sources will not work. Run without --no-system to add them."
fi
[[ $dev -eq 1 ]] && extras="${extras:+$extras,}test"
spec="$REPO${extras:+[$extras]}"
if [[ $dev -eq 1 ]]; then
  "$VENV/bin/python" -m pip install --editable "$spec"
else
  "$VENV/bin/python" -m pip install "$spec"
fi

say "Linking the command to $BIN_DIR/part-grimoire"
mkdir -p "$BIN_DIR"
ln -sf "$VENV/bin/part-grimoire" "$BIN_DIR/part-grimoire"

if [[ $glass -eq 1 ]]; then
  if have cargo; then
    say "Building the scrying glass (part-grimoire gaze). The first build takes some minutes."
    cargo install --quiet --locked --path "$REPO/glass" --root "$PREFIX"
    ln -sf "$PREFIX/bin/scrying-glass" "$BIN_DIR/scrying-glass"
  else
    say "No Rust (cargo): the scrying glass is not built. Install Rust from https://rustup.rs, then run ./install.sh again."
  fi
fi

install_familiar_docker() {
  if ! have docker; then
    say "Installing Docker"
    case "$(pkg_manager)" in
      apt) install_packages docker.io ;;
      dnf) install_packages moby-engine ;;
      pacman) install_packages docker ;;
      zypper) install_packages docker ;;
      *) return 1 ;;
    esac
    sudo systemctl enable --now docker
    sudo usermod -aG docker "$USER"
    echo "You are now in the docker group. Log out and log in again before you use part-grimoire."
    DOCKER=(sudo docker)
  else
    DOCKER=(docker)
  fi
  say "Getting the Bambu Studio image $BAMBU_IMAGE"
  "${DOCKER[@]}" pull "$BAMBU_IMAGE"
  write_settings docker
}

install_familiar_flatpak() {
  if ! have flatpak; then
    say "Installing Flatpak"
    install_packages flatpak
  fi
  flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
  say "Installing Bambu Studio from Flathub"
  flatpak install --user -y --noninteractive flathub "$BAMBU_FLATPAK"
  write_settings flatpak
}

write_settings() {
  mkdir -p "$SETTINGS_DIR"
  {
    echo "[familiar]"
    echo "backend = \"$1\""
    [[ "$1" == docker ]] && echo "image = \"$BAMBU_IMAGE\""
  } > "$SETTINGS_DIR/settings.toml"
  echo "Saved the familiar backend \"$1\" in $SETTINGS_DIR/settings.toml"
}

case "$familiar" in
  docker) install_familiar_docker ;;
  flatpak) install_familiar_flatpak ;;
  skip) say "The familiar is not installed. Set [manifestation] enabled = false in each rubric, or use --no-manifest." ;;
  auto)
    if [[ "$(uname -s)" == Darwin ]]; then
      if have docker; then install_familiar_docker
      else say "Install Bambu Studio from https://bambulab.com/en/download/studio. part-grimoire finds it in /Applications."
      fi
    elif have docker; then install_familiar_docker
    elif have flatpak; then install_familiar_flatpak
    elif [[ $system -eq 1 ]]; then install_familiar_flatpak
    else say "Install Docker or Flatpak, then run ./install.sh --familiar docker (or flatpak)."
    fi ;;
  *) echo "--familiar must be docker, flatpak, or skip" >&2; exit 2 ;;
esac

# Anycubic publishes Anycubic Slicer Next only as an Ubuntu .deb. This Flatpak is an unofficial repack of that .deb.
install_anycubic_flatpak() {
  if ! have flatpak; then
    say "Installing Flatpak"
    install_packages flatpak
  fi
  flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
  flatpak remote-add --user --if-not-exists --from anycubic-slicer-next "$ANYCUBIC_REMOTE"
  say "Installing Anycubic Slicer Next (an unofficial Flatpak of the Anycubic .deb)"
  flatpak install --user -y --noninteractive anycubic-slicer-next "$ANYCUBIC_FLATPAK"
  mkdir -p "$SETTINGS_DIR"
  if grep -qs '^\[familiar\.anycubic\]' "$SETTINGS_DIR/settings.toml"; then
    echo "$SETTINGS_DIR/settings.toml already has [familiar.anycubic]"
    return
  fi
  {
    echo
    echo "[familiar.anycubic]"
    echo "backend = \"flatpak\""
  } >> "$SETTINGS_DIR/settings.toml"
  echo "Saved the familiar anycubic in $SETTINGS_DIR/settings.toml"
}

case "$anycubic" in
  flatpak)
    if [[ "$(uname -s)" == Darwin ]]; then
      say "Install Anycubic Slicer Next from https://www.anycubic.com/slicerNextDownload. part-grimoire finds it in /Applications."
    else
      install_anycubic_flatpak
    fi ;;
  skip) ;;
  *) echo "--anycubic must be flatpak or skip" >&2; exit 2 ;;
esac

say "Checking the installation"
"$VENV/bin/part-grimoire" augur || true
case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *) echo; echo "Add $BIN_DIR to your PATH to run part-grimoire from any folder." ;;
esac
echo
echo "Next: part-grimoire inscribe my-part && part-grimoire cast my-part"
