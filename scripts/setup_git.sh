
#!/bin/bash

# Check Root Access
check_root() {
    if [[ $EUID -ne 0 ]]; then
        echo "Error: Run this script as root."
        return 1
    fi

    echo "Root access confirmed!"
}

check_root || exit 1

# Check if Akshay user exists
if ! id akshay &>/dev/null; then
    echo "Error: User akshay does not exist."
    exit 1
fi

AKSHAY_HOME="/home/akshay"
SSH_DIR="$AKSHAY_HOME/.ssh"

# Update and Upgrade Packages
apt update -y && apt upgrade -y || exit 1

# Install Git and OpenSSH
apt install -y git openssh-client || exit 1

# Configure Git Identity for Akshay
sudo -u akshay git config --global user.name "Akshay Kumar"
sudo -u akshay git config --global user.email "akshaykumar954912@gmail.com"

# Configure Git Shortcuts
touch "$AKSHAY_HOME/.bashrc"

cat >> "$AKSHAY_HOME/.bashrc" <<'EOF'

# Git Shortcuts
alias glog="git log --oneline --graph --decorate"

gclone() {
    git clone "git@github.com:Akshay777-coder/$1.git"
}

gpush() {
    local file="$1"
    shift

    git add "$file" &&
    git commit -m "$*" &&
    git push origin main
}
EOF

# SSH Directory
mkdir -p "$SSH_DIR"
chmod 700 "$SSH_DIR"

# Generate SSH Key Only If It Doesn't Exist
if [[ ! -f "$SSH_DIR/id_ed25519_github" ]]; then
    sudo -u akshay ssh-keygen \
        -t ed25519 \
        -C "ubuntu-akshay" \
        -f "$SSH_DIR/id_ed25519_github" \
        -N ""
else
    echo "SSH key already exists. Skipping generation."
fi

# Configure SSH Permissions
chown -R akshay:akshay "$SSH_DIR"
chmod 700 "$SSH_DIR"
chmod 600 "$SSH_DIR/id_ed25519_github"
chmod 644 "$SSH_DIR/id_ed25519_github.pub"

# Configure SSH
cat > "$SSH_DIR/config" <<'EOF'
Host github.com
    HostName github.com
    User git
    IdentityFile ~/.ssh/id_ed25519_github
    IdentitiesOnly yes
    AddressFamily inet
EOF

chown akshay:akshay "$SSH_DIR/config"
chmod 600 "$SSH_DIR/config"

# Fix Ownership
chown akshay:akshay "$AKSHAY_HOME/.bashrc" "$AKSHAY_HOME/.gitconfig"

# Display Public Key
echo
echo "Your GitHub SSH Public Key:"
cat "$SSH_DIR/id_ed25519_github.pub"

echo
echo "Add this public key to GitHub:"
echo "https://github.com/settings/ssh/new"

echo
echo "Test SSH Connection:"
sudo -u akshay ssh -T git@github.com

echo
echo "======================================"
echo " GitHub SSH Setup Required"
echo "======================================"

echo "1. Copy the public key displayed above."
echo "2. Visit: https://github.com/settings/ssh/new"
echo "3. Add your SSH key to GitHub."
echo
echo "After adding the key, run this command:"
echo "sudo -u akshay ssh -T git@github.com"
echo
echo "Waiting for you to complete GitHub setup is not required."
echo "Run the SSH test manually after adding your key."
