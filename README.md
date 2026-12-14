# Dotfiles

Arch Linux desktop configuration managed by chezmoi. Configuration contains
machine-specific display settings and absolute paths; review it before applying
it on another machine. Planner AI-access permissions and application data are
not tracked. Active GTK bookmark/customization paths, Noctalia avatar/wallpaper
paths, and the Planner color-file path are rendered from the user's home directory.
Monitor selection and some commented examples remain machine-specific.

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
- Installs the stable Rust toolchain and its rust-analyzer component explicitly.
  Sets a stable default only if Rustup has no default; an existing default (such
  as nightly) is preserved. Exports `RUSTUP_TOOLCHAIN=stable` for the entire
  bootstrap so later AUR builds work too, not just Paru's own build.
- Builds Paru if missing **or not runnable** (for example, after a libalpm upgrade),
  inside a unique temporary directory, and verifies `paru --version` afterward.
  An existing `~/paru` directory is never reused or deleted. Paru is installed
  by pacman into `/usr/bin`, not `~/.cargo/bin`; it needs no Cargo PATH entry.
- Includes `playerctl`, `wireplumber` (`wpctl`), `mate-polkit`, and `gcr-4`,
  which supply commands/services referenced by the Niri configuration.
- Includes Nautilus, GitHub CLI, Steam, and Obsidian from the official repositories,
  and `r2modman-bin` in the AUR list. Steam requires the `[multilib]` repository
  to be enabled beforehand; the bootstrap does not enable it automatically.
- Installs the listed AUR applications with Paru's review/confirmation prompts.
  AUR recipes execute third-party code as your user: review them. Availability,
  trustworthiness, and compatibility of live packages are not guaranteed by the
  offline tests.
- Installs Pi when its command is absent using the requested upstream command,
  `curl -fsSL https://pi.dev/install.sh | sh`. This executes live third-party code;
  review the upstream installer before opting in. Existing Pi installations are
  left alone. User-local launcher directories are added to this bootstrap's PATH,
  and `pi --version` must succeed before it continues. Download/install failures
  stop the bootstrap; Pi's installer may prompt for prerequisites.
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

The first two install packages and can prompt. Standalone helpers use full
`pacman -Syu` upgrades, not partial upgrades. The bootstrap passes the internal
`--skip-packages` flag only after its own successful package transaction; do not
use that flag to bypass missing dependencies. Review Paru's upstream
[PKGBUILD](https://aur.archlinux.org/cgit/aur.git/tree/PKGBUILD?h=paru) and supporting
files before running its helper: `makepkg` confirmation prompts are not a
PKGBUILD review interface.

The pwfeedback helper changes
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

## Shell startup and command lookup

Zsh sets user-tool PATH entries before running startup commands, uses `$HOME`
instead of another machine's username, and deduplicates entries. Missing optional
Bun completions, `~/.local/bin/env`, Fastfetch, Fzf, Zoxide, or an unavailable Zinit
checkout no longer cause cascading startup errors. Zinit still downloads plugins
on first use when network access is available. Niri's SSH askpass settings now
live in its `environment` block; exporting them in a spawned child shell never
configured the rest of the session.

After applying shell changes, open a new terminal (or run `exec zsh`). Existing
shells do not automatically reread PATH or configuration changes. Zsh may need
`rehash` to refresh completion/command lookup for newly installed executables.
If Paru still fails, run `command -v paru` and `paru --version`: a missing command
and a shared-library loading error require different fixes. Do not work around
libalpm errors by symlinking incompatible library versions; upgrade the system
and rebuild Paru instead.

## Pi configuration (no credentials)

The reviewed allowlist under `private_dot_pi/private_agent/` manages:

- `settings.json`: theme, default model/provider, and the six installed Pi package
  declarations. Device IDs and changelog/version bookkeeping are omitted.
- `models.json`: LM Studio and llama-swap endpoints on localhost, their model
  definitions, and dummy `not-needed` API keys only.
- `mcp.json`: local FigCraft and Planner commands. Chezmoi renders paths from the
  destination home directory rather than hard-coding `/home/felix`.
- `themes/noctalia.json` and the four custom skills (`deep-research`,
  `figcraft-design`, `rust-code`, `skill-creator`) with their reference documents.
  Skill evaluation fixtures are not needed for normal use and are not copied.

**Not tracked:** `auth.json`, MCP OAuth credentials, `models-store.json`, trust
records, device identity, sessions, missions, logs, caches, backups, installed
runtimes, npm dependencies/lockfiles, or generated extension state. The Git
allowlist blocks unexpected Pi files, and `.chezmoiignore` also excludes known
credential/runtime paths. Do not bulk-add `~/.pi`; review new files individually.
Automated secret-pattern tests are a regression guard, not proof that an arbitrary
future addition contains no secrets. Initially copied resources were also compared
against locally stored credential values without printing those values.

The opt-in bootstrap installs Pi on a new machine; configuration-only applies do
not. Authenticate separately there (`/login` or provider environment variables).
Pi loads/installs declared extension packages at
startup; npm/network access may be required. The runtime and extension versions
are **not pinned** by this configuration. FigCraft and the local Planner release
binary must be installed/built separately; these settings do not provision them.
LM Studio/llama-swap and the listed model files also remain separate installations.
The separately installed `~/.agents/skills/hf-cli` is outside this Pi config copy;
package-provided skills are restored through their package declarations.

Apply with `chezmoi apply --exclude scripts` after reviewing `chezmoi diff`.
These are ordinary managed files: applying can replace local Pi preference edits,
so review the diff and close other Pi sessions before applying. Credentials and
other unmanaged runtime files are left in place; no directory is marked `exact`.
Restart Pi afterward to load the restored configuration.

## Offline verification

Requires Python 3.11+ (for `tomllib`), Bash, standard Linux file utilities, and chezmoi (for template
rendering). No additional Python packages are needed:

```sh
cd "$(chezmoi source-path)"
python3 -m unittest discover -s tests -v
```

Tests use scratch home/config/system directories and an isolated command PATH.
All package, network, service, shell-change, and privileged commands are fakes.
They exercise consent, repeat runs, failure propagation, temporary build cleanup,
TPM preservation, shell opt-in, sudoers validation/conflicts/concurrent edits,
and user-template installation/conflict handling. They also cover a fresh Rustup
default, stable toolchain inheritance by later AUR builds, broken/missing Paru
binaries, and real Zsh startup with a scratch HOME (when Zsh is installed).
They refuse real system writes;
the installer suite skips when run as root because the installers reject root.

The complete configuration is also applied and verified in a scratch home;
rendered JSON/TOML files are parsed, home-relative paths and bookmark URI encoding
are checked, and Niri validates its rendered configuration when available.

Pi checks enforce the reviewed file list, local-only model endpoints and dummy
credentials, credential-pattern exclusions, Git ignore safeguards, and a scratch
apply/verify that preserves unmanaged credentials and sessions. MCP JSON templates
are tested with spaces and quotes in the destination home path.

These checks are not a clean-machine installation test or a live package/AUR
compatibility check. ShellCheck is recommended separately when available.
