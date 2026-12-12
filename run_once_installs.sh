#!/bin/bash

set -euo pipefail
sudo pacman -S --needed git
sudo sed -i "/\[multilib\]/,/Include/"'s/^#//' /etc/pacman.conf
sudo pacman -Syu
sudo pacman -S --needed niri
cd ~/

source ./scripts/install_paru.sh
bash ./scripts/install_zsh.sh

sudo pacman -S --needed --noconfirm ttf-jetbrains-mono-nerd curl unzip kitty seahorse xwayland-satellite fzf btop fastfetch ripgrep tmux adw-gtk-theme neovim wl-clipboard
sudo pacman -S --needed --noconfirm yazi jq poppler fd resvg imagemagick tree-sitter-cli gnome-keyring seahorse noctalia

for pkg in alacritty; do
    pacman -Qi "$pkg" &>/dev/null && sudo pacman -R --noconfirm "$pkg"
done
rustup component add rust-analyzer
export PATH=~/.cargo/bin:$PATH

paru -S --norebuild --needed vesktop 1password spicetify paru libadwaita-without-adwaita zen-browser-bin spotify

if ! [ -d "/usr/share/sddm/themes/sddm-astronaut-theme" ]; then
    while true; do
        read -p "Do you wish to install Sddm Astronaut Theme? [y/n] " yn
        case $yn in
            [Yy]*)
                cd /tmp
                echo "Installing Astronaut theme"
                bash -c "$(curl -fsSL https://raw.githubusercontent.com/keyitdev/sddm-astronaut-theme/master/setup.sh)"
                cd ~/
                break
                ;;
            [Nn]*)
                echo "Skipping Astronaut theme installation."
                break
                ;;
            *)
                echo "Please answer y or n."
                ;;
        esac
    done
fi


gsettings set org.gnome.desktop.interface gtk-theme 'adw-gtk3'
gsettings set org.gnome.desktop.interface icon-theme 'Papirus'
gtk4-update-icon-cache

# xdg-mime default yazi.desktop inode/directory
systemctl enable --user gcr-ssh-agent.socket --now

if ! [ -d "~/.tmux/plugins/tpm" ]; then
    git clone https://github.com/tmux-plugins/tpm ~/.tmux/plugins/tpm
fi
