#!/bin/bash

echo "🚀 Starting Akshay's Ubuntu Development Setup..."

# Update system
echo "📦 Updating packages..."
sudo apt update && sudo apt upgrade -y


# Install essential tools
echo "🛠 Installing essential packages..."
sudo apt install -y \
git \
curl \
wget \
vim \
nano \
unzip \
zip \
build-essential \
python3 \
python3-pip \
python3-venv


# Setup aliases
echo "⚡ Installing bash aliases..."

if [ -f aliases/bash_aliases.txt ]; then
    cp aliases/bash_aliases.txt ~/.bashrc
    echo "✅ Bash aliases restored"
else
    echo "⚠️ aliases/bash_aliases.txt not found"
fi


# Python environments
echo "🐍 Setting up Python environments..."

mkdir -p ~/venvs


if [ ! -d ~/venvs/datascience ]; then
    python3 -m venv ~/venvs/datascience
fi


if [ ! -d ~/venvs/webdev ]; then
    python3 -m venv ~/venvs/webdev
fi


# Install Python packages
if [ -f python/requirements-datascience.txt ]; then
    source ~/venvs/datascience/bin/activate
    pip install -r python/requirements-datascience.txt
    deactivate
fi


if [ -f python/requirements-webdev.txt ]; then
    source ~/venvs/webdev/bin/activate
    pip install -r python/requirements-webdev.txt
    deactivate
fi


# Node global packages
echo "🟢 Setting up Node packages..."

if [ -f node/global-packages.txt ]; then
    npm install -g \
    typescript \
    vite \
    express-generator \
    nodemon \
    prettier \
    eslint
fi


echo "🎉 Setup completed!"
echo "Restart terminal to apply changes."
