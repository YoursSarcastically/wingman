#!/bin/sh
# Install Wingman, the open-source voice and screen agent, in one line:
#
#   curl -fsSL https://yourssarcastically.github.io/wingman/install.sh | sh
#
# macOS 14+: downloads Wingman-macOS.dmg from the latest release of
# https://github.com/YoursSarcastically/wingman, checks it against SHA256SUMS from the same release, copies
# Wingman.app to /Applications (or ~/Applications when /Applications is not
# writable), clears the download quarantine flag on that app only, and opens it.
# Linux: puts the AppImage in ~/.local/bin/wingman after the same check.
# Windows: prints the MSI link.
#
# A checksum that is missing or does not match stops the script before
# anything is mounted or installed. It never uses sudo.
#
# Optional settings (environment):
#   WINGMAN_INSTALL_DIR   where Wingman.app (macOS) or wingman (Linux) goes
#   WINGMAN_NO_OPEN=1     do not open the app when done
#   WINGMAN_RELEASE_URL   fetch release files from here instead (mirrors, tests)
#   WINGMAN_OS, WINGMAN_ARCH   override uname (tests)
set -eu

REPO='YoursSarcastically/wingman'
DMG_NAME=Wingman-macOS.dmg
APPIMAGE_NAME=Wingman-linux-x86_64.AppImage
MSI_NAME=Wingman-windows-x64.msi
SUMS_NAME=SHA256SUMS

TMP=""
MNT=""
STAGE=""

say() { printf '%s\n' "$*"; }
fail() {
  printf 'error: %s\n' "$*" >&2
  exit 1
}

cleanup() {
  if [ -n "$MNT" ]; then
    hdiutil detach -quiet "$MNT" >/dev/null 2>&1 || hdiutil detach -force -quiet "$MNT" >/dev/null 2>&1 || true
  fi
  if [ -n "$STAGE" ]; then rm -rf "$STAGE"; fi
  if [ -n "$TMP" ]; then rm -rf "$TMP"; fi
}

release_base() {
  if [ -n "${WINGMAN_RELEASE_URL:-}" ]; then
    BASE=${WINGMAN_RELEASE_URL%/}
    return
  fi
  case "$REPO" in
    *'{{'*) fail "this is the unrendered template of the installer; use the one-liner from the README" ;;
  esac
  BASE="https://github.com/$REPO/releases/latest/download"
}

# fetch <url> <file>: HTTPS only (file:// for a local mirror), redirects HTTPS only.
fetch() {
  curl -fsSL --proto '=https,file' --proto-redir '=https' --retry 2 -o "$2" "$1" \
    || fail "could not download $1 (is there a release with this file yet?)"
}

sha256_of() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | awk '{print $1}'
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$1" | awk '{print $1}'
  else
    echo "none"
  fi
}

# verify <file> <name>: the file's SHA-256 must equal the line for <name> in SHA256SUMS.
verify() {
  expected=$(awk -v n="$2" '{ f = $2; sub(/^\*/, "", f); if (f == n) { print tolower($1); exit } }' "$TMP/$SUMS_NAME")
  [ -n "$expected" ] || fail "$2 is not listed in $SUMS_NAME; nothing was installed"
  case "$expected" in
    *[!0-9a-f]*) fail "$SUMS_NAME has a malformed line for $2; nothing was installed" ;;
  esac
  [ "${#expected}" -eq 64 ] || fail "$SUMS_NAME has a malformed line for $2; nothing was installed"
  actual=$(sha256_of "$1")
  [ "$actual" != "none" ] || fail "need sha256sum or shasum to check the download; nothing was installed"
  [ "$actual" = "$expected" ] || fail "checksum mismatch for $2 (expected $expected, got $actual); nothing was installed"
  say "Checksum OK ($2)"
}

download_checked() {
  TMP=$(mktemp -d "${TMPDIR:-/tmp}/wingman-install.XXXXXX")
  say "Downloading $1"
  fetch "$BASE/$SUMS_NAME" "$TMP/$SUMS_NAME"
  fetch "$BASE/$1" "$TMP/$1"
  verify "$TMP/$1" "$1"
}

install_macos() {
  ver=$(sw_vers -productVersion 2>/dev/null || echo 0)
  major=${ver%%.*}
  [ "$major" -ge 14 ] 2>/dev/null || fail "Wingman needs macOS 14 or newer (this Mac has $ver)."
  command -v hdiutil >/dev/null 2>&1 || fail "hdiutil not found"

  if [ -n "${WINGMAN_INSTALL_DIR:-}" ]; then
    DEST=$WINGMAN_INSTALL_DIR
  elif [ -w /Applications ]; then
    DEST=/Applications
  else
    DEST="$HOME/Applications"
    say "/Applications is not writable for this user, installing to $DEST"
  fi

  download_checked "$DMG_NAME"

  MNT="$TMP/mnt"
  mkdir "$MNT"
  hdiutil attach -nobrowse -readonly -noautoopen -quiet -mountpoint "$MNT" "$TMP/$DMG_NAME" \
    || fail "could not open $DMG_NAME"
  [ -d "$MNT/Wingman.app" ] || fail "Wingman.app is not in $DMG_NAME"

  mkdir -p "$DEST" || fail "cannot create $DEST"
  [ -w "$DEST" ] || fail "cannot write to $DEST"
  STAGE="$DEST/.Wingman.app.installing"
  rm -rf "$STAGE"
  ditto "$MNT/Wingman.app" "$STAGE" || fail "could not copy Wingman.app to $DEST"
  hdiutil detach -quiet "$MNT" >/dev/null 2>&1 || hdiutil detach -force -quiet "$MNT" >/dev/null 2>&1 || true
  MNT=""

  if [ -e "$DEST/Wingman.app" ]; then
    rm -rf "$DEST/Wingman.app" || fail "could not replace $DEST/Wingman.app"
  fi
  mv "$STAGE" "$DEST/Wingman.app" || fail "could not move Wingman.app into $DEST"
  STAGE=""
  # Only this app, and only after its checksum matched.
  xattr -dr com.apple.quarantine "$DEST/Wingman.app" 2>/dev/null || true
  say "Installed $DEST/Wingman.app"

  if pgrep -x Wingman >/dev/null 2>&1; then
    say "Wingman is running: quit it from the menu bar and open it again to use this version."
  fi
  if [ "${WINGMAN_NO_OPEN:-0}" != 1 ]; then
    open "$DEST/Wingman.app" || say "Open it from $DEST."
  fi
}

install_linux() {
  arch=${WINGMAN_ARCH:-$(uname -m)}
  case "$arch" in
    x86_64 | amd64) ;;
    *) fail "the Linux build is for x86_64; this machine is $arch" ;;
  esac
  DEST=${WINGMAN_INSTALL_DIR:-"$HOME/.local/bin"}

  download_checked "$APPIMAGE_NAME"

  mkdir -p "$DEST" || fail "cannot create $DEST"
  chmod 755 "$TMP/$APPIMAGE_NAME"
  mv "$TMP/$APPIMAGE_NAME" "$DEST/wingman" || fail "could not write $DEST/wingman"
  say "Installed $DEST/wingman"
  case ":$PATH:" in
    *":$DEST:"*) say "Run: wingman" ;;
    *) say "Run: $DEST/wingman (or add $DEST to your PATH)" ;;
  esac
}

main() {
  trap cleanup EXIT
  trap 'exit 130' INT TERM
  command -v curl >/dev/null 2>&1 || fail "curl not found"
  release_base
  os=${WINGMAN_OS:-$(uname -s)}
  case "$os" in
    Darwin | darwin) install_macos ;;
    Linux | linux) install_linux ;;
    MINGW* | MSYS* | CYGWIN* | Windows* | windows)
      say "On Windows, download and run the installer:"
      say "  $BASE/$MSI_NAME"
      say "Check it against $BASE/$SUMS_NAME"
      ;;
    *) fail "no Wingman build for $os" ;;
  esac
}

# Everything runs from here, so a download cut short by the network runs nothing.
main "$@"
