# Dotfiles

Arch Linux desktop configuration managed by chezmoi. Configuration contains
machine-specific display settings and absolute paths; review it before applying
it on another machine. Planner AI-access permissions and application data are
not tracked.

## Configuration-only updates

Review changes, then apply without executing bootstrap scripts:

```sh
chezmoi diff
chezmoi apply --exclude scripts
```

Repository documentation, license, and tests are excluded from the home-directory
target state. Fastfetch's current live directory permissions may still differ
from chezmoi's normal directory mode; configuration contents are tracked.

## Bootstrap: explicit opt-in

`run_once_installs.sh.tmpl` is a **system bootstrap**, not an ordinary settings
update. Run it as a regular user on Arch Linux with working `sudo`, `pacman`,
network access, and a configured package mirror. It resolves helpers from the
chezmoi source directory rather than the current working directory. Review the
rendered script and the AUR package list before opting in:

```sh
chezmoi execute-template --file "$(chezmoi source-path)/run_once_installs.sh.tmpl"
DOTFILES_BOOTSTRAP_CONFIRM=yes chezmoi apply
```

Without that environment variable the bootstrap asks for `yes` on an interactive
terminal, or fails before system changes when stdin is not a terminal. Canceling
returns failure so chezmoi does not record an unperformed bootstrap as successful.
Other configuration changes may already have been applied before the script runs;
chezmoi application is not a transaction. A run-once script is tracked by its
contents, so editing it can make it pending again.

The bootstrap:

- Performs a full `pacman -Syu --needed` transaction, including build tools,
  Rustup, the desktop applications, and the Papirus icon theme. It leaves package
  confirmation prompts enabled and does not edit `pacman.conf`.
- Installs the stable Rust toolchain and its rust-analyzer component explicitly;
  it does not change the global default Rust toolchain.
- Builds Paru only if missing, inside a unique temporary directory. An existing
  `~/paru` directory is never reused or deleted.
- Installs the listed AUR applications with Paru's review/confirmation prompts.
  AUR recipes execute third-party code as your user: review them. Availability,
  trustworthiness, and compatibility of live packages are not guaranteed by the
  offline tests.
- Installs Zsh and checks the account's configured login shell rather than
  `$SHELL`. Changing the login shell requires its own interactive confirmation,
  or `DOTFILES_CHANGE_SHELL=yes` for an explicit noninteractive opt-in.
- Applies GTK preferences and enables the GCR SSH-agent socket only when a D-Bus
  session is present and the relevant schema/service is available. A missing
  session is reported as skipped; finish those steps in a desktop session.
- Clones TPM only when its path is absent, preserves existing Git checkouts, and
  refuses an existing non-Git directory instead of overwriting it. Existing TPM
  checkouts are not updated automatically.

It does **not** remove Alacritty or other existing applications, replace core GTK
libraries, download/execute an SDDM theme installer, or manually rebuild icon
caches (package hooks handle caches). Those former automatic actions require
separate manual review. It does not install every application referenced by every
personal configuration file.

Partial failures are not rolled back: packages may already be installed. Correct
the reported error, review the pending changes, and retry. Successful repeat runs
avoid duplicate TPM clones and preserve user data.

## Optional helpers

Invoke helpers with Bash, not `source`:

```sh
bash "$(chezmoi source-path)/scripts/install_paru.sh"
bash "$(chezmoi source-path)/scripts/install_zsh.sh"
bash "$(chezmoi source-path)/scripts/enable_pwfeedback.sh"
bash "$(chezmoi source-path)/scripts/setup_noctalia_templates.sh"
```

The first two install packages and can prompt. The pwfeedback helper changes
sudoers: it validates the current configuration and a staged, root-owned `0440`
drop-in with `visudo`, then installs without overwriting an existing conflicting
file. It does not infer effective sudo policy by searching comments in sudoers.
Review existing rules manually if there is a conflict.

The Noctalia helper now installs only the user-owned Planner integration from
this repository, honoring `XDG_CONFIG_HOME`. It preflights both source files and
conflicts, skips identical files, and refuses to overwrite user edits. It does
not touch the old system Quickshell/GTK template directory. It also accepts the
dotfiles source directory as its sole argument when chezmoi is unavailable.
Historical GTK template assets are retained but are not installed by this helper.
Normally chezmoi already manages the Planner integration; the helper is optional.

`run_once_enable_daemons.sh` is a retained empty historical hook. Session service
activation is handled by the guarded main bootstrap instead.

## Offline verification

Requires Python 3, Bash, standard Linux file utilities, and chezmoi (for template
rendering). No additional Python packages are needed:

```sh
cd "$(chezmoi source-path)"
python3 -m unittest discover -s tests -v
```

Tests use scratch home/config/system directories and an isolated command PATH.
All package, network, service, shell-change, and privileged commands are fakes.
They exercise consent, repeat runs, failure propagation, temporary build cleanup,
TPM preservation, shell opt-in, sudoers validation/conflicts/concurrent edits,
and user-template installation/conflict handling. They refuse real system writes;
the installer suite skips when run as root because the installers reject root.

These checks are not a clean-machine installation test or a live package/AUR
compatibility check. ShellCheck is recommended separately when available.
