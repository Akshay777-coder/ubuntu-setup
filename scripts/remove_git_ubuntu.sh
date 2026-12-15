#!/bin/bash

# Checks if User Loggedin as root or not
check_root() {
    if [[ $EUID -ne 0 ]]; then
        echo "Error: You must use this script as Root User."
        return 1
    fi
    echo "Root access confirmed!"
    return 0
}

check_root || exit 1

# Remove Git and OpenSSH Packages
apt purge -y git git-man openssh-client openssh-server openssh-sftp-server

# Remove Unused Dependencies
apt autoremove --purge -y
apt autoclean

# Remove SSH Configurations and Keys
rm -rf /home/akshay/.ssh
rm -rf /root/.ssh
rm -rf /etc/ssh

# Remove Git Configurations
rm -f /home/akshay/.gitconfig
rm -f /root/.gitconfig
rm -f /etc/gitconfig

rm -rf /home/akshay/.config/git
rm -rf /root/.config/git

# Varification
dpkg -l | grep -E 'git|openssh'

command -v git
command -v ssh
command -v sshd
