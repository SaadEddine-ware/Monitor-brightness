#!/bin/bash
# xbrt installer
# Run: ./install.sh

echo "  Installing xbrt..."

# Create bin directory
mkdir -p ~/.local/bin

# Symlink
ln -sf "$(pwd)/xbrt.py" ~/.local/bin/xbrt
chmod +x "$(pwd)/xbrt.py"

# Desktop file
mkdir -p ~/.local/share/applications
cat > ~/.local/share/applications/xbrt.desktop << EOF
[Desktop Entry]
Name=xbrt Brightness
Comment=Monitor brightness control
Exec=$(python3 -c "import sys; print(sys.executable)") $(pwd)/xbrt.py widget
Icon=display-brightness
Terminal=false
Type=Application
Categories=Utility;System;
EOF

# Autostart
mkdir -p ~/.config/autostart
cat > ~/.config/autostart/xbrt.desktop << EOF
[Desktop Entry]
Type=Application
Name=Xbrt Brightness
Comment=Restore brightness on login
Exec=$(python3 -c "import sys; print(sys.executable)") -c "from pathlib import Path; exec(Path('$(pwd)/xbrt.py').read_text().split('def main')[0]); restore_brightness()"
Hidden=false
NoDisplay=true
EOF

echo "  ✓ Installed!"
echo "  Run: xbrt help"
echo "  Or search 'xbrt' in your application menu"
