#!/bin/bash
# Invoke with bash; do not source this helper into your login shell.
set -euo pipefail

if (( EUID == 0 )); then
    printf 'Build AUR packages as your regular user, not root.\n' >&2
    exit 1
fi

skip_packages=false
case "${1:-}" in
    '') ;;
    --skip-packages) skip_packages=true ;;
    *) printf 'Usage: bash install_paru.sh [--skip-packages]\n' >&2; exit 2 ;;
esac
if (( $# > 1 )); then
    printf 'Too many arguments.\n' >&2
    exit 2
fi

# An executable can exist but fail to load after a libalpm/pacman upgrade.
if command -v paru >/dev/null 2>&1; then
    if paru --version >/dev/null 2>&1; then
        printf 'paru is already installed and runnable.\n'
        exit 0
    fi
    printf 'Existing paru is not runnable; rebuilding against the current system.\n' >&2
fi

# The bootstrap already upgraded these packages. Standalone use must also avoid
# a partial Arch upgrade when installing build dependencies.
if [[ "$skip_packages" != true ]]; then
    sudo pacman -Syu --needed git base-devel rustup
fi
export RUSTUP_TOOLCHAIN=stable
rustup toolchain install stable --profile minimal
if ! rustup default >/dev/null 2>&1; then
    rustup default stable
fi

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
    # Keep dependency/installation confirmation prompts. Review the upstream
    # PKGBUILD before invoking this helper; makepkg itself is not a review UI.
    makepkg -si
)
# Forget any cached executable location before checking the installed package.
hash -r
if ! command -v paru >/dev/null 2>&1 || ! paru --version >/dev/null 2>&1; then
    printf 'The build finished but paru is missing or cannot run. Check PATH and shared-library errors from paru --version.\n' >&2
    exit 1
fi
