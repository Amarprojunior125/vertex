#!/bin/bash
# Enable or disable USB-C peripheral (OTG) mode on the Raspberry Pi 4/5.
# After enabling: power the Pi from the GPIO 5V pins, plug USB-C into the
# target PC, then reboot. This script never reboots the Pi.
set -e

CFG=""
for f in /boot/firmware/config.txt /boot/config.txt; do
    if [ -f "$f" ] && grep -q 'arm_boost\|dtparam\|dtoverlay' "$f" 2>/dev/null; then
        CFG="$f"
        break
    fi
done
if [ -z "$CFG" ]; then
    echo "No boot config.txt found" >&2
    exit 1
fi
LINE='dtoverlay=dwc2,dr_mode=peripheral'

status() {
    echo "config: $CFG"
    if grep -q "^${LINE}$" "$CFG"; then
        echo "otg config: ENABLED"
    else
        echo "otg config: off"
    fi
    echo "udc: $(ls /sys/class/udc 2>/dev/null | tr '\n' ' ')"
    if [ -e /dev/hidg0 ]; then echo "hidg0: present"; else echo "hidg0: missing"; fi
}

case "${1:-status}" in
    status)
        status
        ;;
    enable)
        if [ "$(id -u)" -ne 0 ]; then echo "Run as root (sudo)" >&2; exit 1; fi
        if grep -q "^${LINE}$" "$CFG"; then
            echo "Already enabled in $CFG"
            status
            exit 0
        fi
        backup="${CFG}.bak-badusb-$(date +%Y%m%d-%H%M%S)"
        cp -a "$CFG" "$backup"
        echo "Backup: $backup"
        printf '\n[all]\n%s\n' "$LINE" >> "$CFG"
        echo "Added to $CFG:"
        echo "  [all]"
        echo "  $LINE"
        echo
        echo "Now do this:"
        echo "  1. Power the Pi from the GPIO 5V and GND pins (not USB-C)."
        echo "  2. Plug the Pi USB-C port into the target computer."
        echo "  3. Reboot: sudo reboot"
        echo "USB-C will not power the Pi after the reboot."
        ;;
    disable)
        if [ "$(id -u)" -ne 0 ]; then echo "Run as root (sudo)" >&2; exit 1; fi
        backup="${CFG}.bak-badusb-off-$(date +%Y%m%d-%H%M%S)"
        cp -a "$CFG" "$backup"
        if grep -q "^${LINE}$" "$CFG"; then
            grep -v "^${LINE}$" "$CFG" > "$CFG.tmp"
            cat "$CFG.tmp" > "$CFG"
            rm -f "$CFG.tmp"
            echo "Removed OTG line from $CFG (backup: $backup)"
        else
            echo "OTG line not present in $CFG"
        fi
        echo "Reboot to return the USB-C port to normal."
        ;;
    *)
        echo "Usage: $0 {status|enable|disable}" >&2
        exit 2
        ;;
esac
