#!/bin/bash
# Stop Fennec and start the LCD launcher (runs in its own transient unit).
sleep 0.4
/usr/bin/systemctl stop pwnagotchi-manual.service pwnagotchi.service
sleep 0.4
/usr/bin/systemctl start lcd-launcher.service
