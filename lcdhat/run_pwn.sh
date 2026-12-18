#!/bin/bash
pkill -f '/home/amarpi/lcdhat/menu.py' 2>/dev/null
pkill -f '/home/amarpi/lcdhat/pwn_ui.py' 2>/dev/null
pkill -f 'python3 menu.py' 2>/dev/null
pkill -f 'python3 pwn_ui.py' 2>/dev/null
sleep 0.5
cd /home/amarpi/lcdhat || exit 1
nohup python3 pwn_ui.py > /tmp/pwn_ui.log 2>&1 &
sleep 3
cat /tmp/pwn_ui.log
pgrep -af 'pwn_ui.py'
