#!/bin/bash
# Invoke with bash; do not source this helper into your login shell.
set -euo pipefail

if (( EUID == 0 )); then
    printf 'Build AUR packages as your regular user, not root.\n' >&2
    exit 1
fi

if command -v paru >/dev/null 2>&1; then
    printf 'paru is already installed.\n'
    exit 0
fi

sudo pacman -S --needed git base-devel rustup
rustup toolchain install stable --profile minimal

build_dir=$(mktemp -d "${TMPDIR:-/tmp}/dotfiles-paru.XXXXXXXX")
cleanup() {
    # Only remove the unique directory created by this invocation.
    rm -rf -- "$build_dir"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

git clone -- https://aur.archlinux.org/paru.git "$build_dir/paru"
(
    cd -- "$build_dir/paru"
    # Keep makepkg's review/confirmation prompts. No global default-toolchain change.
    RUSTUP_TOOLCHAIN=stable makepkg -si
)
command -v paru >/dev/null 2>&1 || {
    printf 'The build finished but paru is not on PATH. Check the package installation.\n' >&2
    exit 1
}
