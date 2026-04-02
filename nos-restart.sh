#!/bin/bash
pkill -f "python3 main.py" 2>/dev/null
sleep 0.5
SWAYSOCK=$(ls /run/user/1000/sway-ipc.*.sock 2>/dev/null | head -1) \
    swaymsg exec "foot --app-id=nos bash -c 'cd /home/gray/nOS && source venv/bin/activate && python3 main.py'"
echo "nOS restarted."
