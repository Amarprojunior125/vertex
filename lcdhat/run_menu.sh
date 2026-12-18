#!/bin/bash
pkill -f '/home/amarpi/lcdhat/menu.py' 2>/dev/null
pkill -f 'python3 menu.py' 2>/dev/null
sleep 0.5
cd /home/amarpi/lcdhat || exit 1
nohup python3 menu.py > /tmp/menu.log 2>&1 &
sleep 3
cat /tmp/menu.log
pgrep -af 'menu.py'
