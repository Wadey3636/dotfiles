#!/bin/bash
# Install the current user-owned Planner integration, not legacy system GTK files.
set -euo pipefail
umask 077

if (( EUID == 0 )); then
    printf 'Install user templates as your regular user, not root.\n' >&2
    exit 1
fi
if (( $# > 1 )); then
    printf 'Usage: bash %s [dotfiles-source-directory]\n' "$0" >&2
    exit 1
fi
if (( $# == 1 )); then
    source_dir=$1
else
    source_dir=$(chezmoi source-path)
fi
config_dir=${XDG_CONFIG_HOME:-$HOME/.config}
source_files=(
    "$source_dir/private_dot_config/noctalia/planner.toml"
    "$source_dir/private_dot_config/noctalia/templates/planner-colors.toml"
)
target_files=(
    "$config_dir/noctalia/planner.toml"
    "$config_dir/noctalia/templates/planner-colors.toml"
)

# Check every input/conflict before writing anything. Never replace user edits.
for index in "${!source_files[@]}"; do
    source_file=${source_files[$index]}
    target_file=${target_files[$index]}
    if [[ ! -f "$source_file" ]]; then
        printf 'Missing template source: %s\n' "$source_file" >&2
        exit 1
    fi
    if [[ -e "$target_file" || -L "$target_file" ]]; then
        if [[ -L "$target_file" || ! -f "$target_file" ]] || ! cmp -s -- "$source_file" "$target_file"; then
            printf 'Refusing to overwrite existing template: %s\n' "$target_file" >&2
            exit 1
        fi
    fi
done

staged=''
cleanup() {
    if [[ -n "$staged" ]]; then
        rm -f -- "$staged"
    fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
for index in "${!source_files[@]}"; do
    target_file=${target_files[$index]}
    if [[ -e "$target_file" ]]; then
        continue
    fi
    target_dir=$(dirname -- "$target_file")
    mkdir -p -- "$target_dir"
    staged=$(mktemp "$target_dir/.planner-template.XXXXXXXX")
    install -m 0644 -- "${source_files[$index]}" "$staged"
    ln -- "$staged" "$target_file"
    rm -f -- "$staged"
    staged=''
done
printf 'Planner user templates are installed. Existing system GTK templates were not modified.\n'
