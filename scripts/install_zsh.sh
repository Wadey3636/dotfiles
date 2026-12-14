#!/bin/bash
set -euo pipefail

if (( EUID == 0 )); then
    printf 'Configure the login shell as your regular user, not root.\n' >&2
    exit 1
fi

if (( $# > 1 )); then
    printf 'Too many arguments.\n' >&2
    exit 2
fi
case "${1:-}" in
    '') sudo pacman -Syu --needed zsh zoxide curl ;;
    --skip-packages) ;; # Only for callers that already installed prerequisites.
    *) printf 'Usage: bash install_zsh.sh [--skip-packages]\n' >&2; exit 2 ;;
esac
zsh_path=$(command -v zsh)
username=$(id -un)
passwd_entry=$(getent passwd "$username")
login_shell=${passwd_entry##*:}
if [[ "$login_shell" == "$zsh_path" || "$login_shell" == /bin/zsh || "$login_shell" == /usr/bin/zsh ]]; then
    printf 'zsh is already the configured login shell.\n'
    exit 0
fi

# $SHELL describes the inherited environment, not necessarily the account setting.
if [[ ${DOTFILES_CHANGE_SHELL:-} != yes ]]; then
    if [[ ! -t 0 ]]; then
        printf 'Leaving login shell unchanged; set DOTFILES_CHANGE_SHELL=yes to opt in.\n'
        exit 0
    fi
    read -r -p "Change the login shell for $username to $zsh_path? [y/N] " answer
    if [[ "$answer" != y && "$answer" != Y ]]; then
        printf 'Leaving login shell unchanged.\n'
        exit 0
    fi
fi
chsh -s "$zsh_path"
