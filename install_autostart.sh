#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "Conway Desktop - Autostart Installation"
echo "========================================"
echo ""
echo "This will configure Conway Desktop to start automatically at login."
echo ""
echo "Choose installation method:"
echo "  1. XDG Autostart (recommended for most desktop environments)"
echo "  2. Systemd user service (alternative method)"
echo "  3. Install both"
echo ""
read -p "Enter choice [1/2/3]: " -n 1 -r
echo
echo ""

# Install XDG Autostart if choice is 1 or 3
if [[ $REPLY == "1" ]] || [[ $REPLY == "3" ]]; then
    echo "Installing XDG Autostart entry..."
    mkdir -p ~/.config/autostart
    cp conway-desktop.desktop ~/.config/autostart/
    chmod +x ~/.config/autostart/conway-desktop.desktop
    echo "✓ Installed to ~/.config/autostart/conway-desktop.desktop"
    echo ""
fi

# Install systemd service if choice is 2 or 3
if [[ $REPLY == "2" ]] || [[ $REPLY == "3" ]]; then
    echo "Installing systemd user service..."
    mkdir -p ~/.config/systemd/user
    cp conway-desktop.service ~/.config/systemd/user/
    systemctl --user daemon-reload
    systemctl --user enable conway-desktop.service
    echo "✓ Service installed and enabled"
    echo ""
    read -p "Start the service now? [Y/n]: " -n 1 -r START_NOW
    echo
    if [[ $START_NOW =~ ^[Yy]$ ]] || [[ -z $START_NOW ]]; then
        systemctl --user start conway-desktop.service
        echo "✓ Service started"
        echo ""
        echo "Check status: systemctl --user status conway-desktop"
    fi
    echo ""
fi

# Validate choice
if [[ ! $REPLY =~ ^[123]$ ]]; then
    echo "Invalid choice. Exiting."
    exit 1
fi

echo "Installation complete!"
echo ""
echo "Conway Desktop will start automatically at next login."
echo ""
echo "Manage autostart:"
if [[ $REPLY == "1" ]] || [[ $REPLY == "3" ]]; then
    echo "  Remove XDG: rm ~/.config/autostart/conway-desktop.desktop"
fi
if [[ $REPLY == "2" ]] || [[ $REPLY == "3" ]]; then
    echo "  Stop service:    systemctl --user stop conway-desktop"
    echo "  Disable service: systemctl --user disable conway-desktop"
    echo "  View logs:       journalctl --user -u conway-desktop -f"
fi
