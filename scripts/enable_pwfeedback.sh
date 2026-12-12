#!/bin/bash
# Opt-in helper: validate sudoers and never overwrite an existing custom drop-in.
set -euo pipefail

candidate=$(mktemp "${TMPDIR:-/tmp}/dotfiles-pwfeedback.XXXXXXXX")
staged=''
cleanup() {
    rm -f -- "$candidate"
    if [[ -n "$staged" ]]; then
        sudo rm -f -- "$staged"
    fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

printf 'Defaults pwfeedback\n' > "$candidate"
sudo visudo -c
sudo visudo -cf "$candidate"
target=/etc/sudoers.d/pwfeedback
if sudo test -L "$target"; then
    printf 'Refusing to use symlinked sudoers drop-in: %s\n' "$target" >&2
    exit 1
fi
if sudo test -e "$target"; then
    if sudo cmp -s -- "$candidate" "$target"; then
        printf 'The pwfeedback drop-in is already installed.\n'
        exit 0
    fi
    printf 'Refusing to overwrite %s; review its existing configuration manually.\n' "$target" >&2
    exit 1
fi

# Stage and validate on the same filesystem before an atomic, no-clobber install.
staged=$(sudo mktemp /etc/sudoers.d/.dotfiles-pwfeedback.XXXXXXXX)
sudo install -o root -g root -m 0440 -- "$candidate" "$staged"
sudo visudo -cf "$staged"
# A hard link fails rather than overwriting if another writer created the target.
sudo ln -- "$staged" "$target"
sudo rm -f -- "$staged"
staged=''
printf 'Installed validated pwfeedback drop-in.\n'
