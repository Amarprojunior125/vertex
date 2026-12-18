"""Create and remove a USB HID keyboard gadget on the Pi (configfs).

Needs OTG peripheral mode on the USB-C port:
  dtoverlay=dwc2,dr_mode=peripheral in /boot/firmware/config.txt
  and power through the GPIO 5V pins.
"""

import os
import subprocess
import time

GADGET_DIR = "/sys/kernel/config/usb_gadget/badusb"
HID_DEV = "/dev/hidg0"

REPORT_DESC = bytes([
    0x05, 0x01, 0x09, 0x06, 0xA1, 0x01,
    0x05, 0x07, 0x19, 0xE0, 0x29, 0xE7,
    0x15, 0x00, 0x25, 0x01, 0x75, 0x01,
    0x95, 0x08, 0x81, 0x02,
    0x95, 0x01, 0x75, 0x08, 0x81, 0x01,
    0x95, 0x06, 0x75, 0x08, 0x15, 0x00,
    0x25, 0x65, 0x05, 0x07, 0x19, 0x00,
    0x29, 0x65, 0x81, 0x00, 0xC0,
])


def find_udc():
    try:
        names = sorted(os.listdir("/sys/class/udc"))
        return names[0] if names else None
    except OSError:
        return None


def write_file(path, data):
    with open(path, "w") as f:
        f.write(data)


def gadget_up():
    """Create the HID keyboard gadget. Returns (True, msg) or (False, msg)."""
    udc = find_udc()
    if not udc:
        return (False, "OTG device mode is off")
    if os.path.exists(HID_DEV):
        return (True, "HID ready")
    try:
        subprocess.run(["modprobe", "libcomposite"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.makedirs("/sys/kernel/config", exist_ok=True)
        try:
            os.listdir("/sys/kernel/config/usb_gadget")
        except OSError:
            subprocess.run(["mount", "-t", "configfs", "none",
                            "/sys/kernel/config"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not os.path.isdir(GADGET_DIR):
            os.makedirs(GADGET_DIR)
        write_file(GADGET_DIR + "/idVendor", "0x1d6b")
        write_file(GADGET_DIR + "/idProduct", "0x0104")
        write_file(GADGET_DIR + "/bcdDevice", "0x0100")
        write_file(GADGET_DIR + "/bcdUSB", "0x0200")
        os.makedirs(GADGET_DIR + "/strings/0x409", exist_ok=True)
        write_file(GADGET_DIR + "/strings/0x409/serialnumber", "pi4badusb01")
        write_file(GADGET_DIR + "/strings/0x409/manufacturer", "Raspberry Pi")
        write_file(GADGET_DIR + "/strings/0x409/product", "Pi BadUSB Keyboard")
        os.makedirs(GADGET_DIR + "/configs/c.1/strings/0x409", exist_ok=True)
        write_file(GADGET_DIR + "/configs/c.1/strings/0x409/configuration",
                   "HID Keyboard")
        write_file(GADGET_DIR + "/configs/c.1/MaxPower", "250")
        func = GADGET_DIR + "/functions/hid.usb0"
        if not os.path.isdir(func):
            os.makedirs(func)
        write_file(func + "/protocol", "1")
        write_file(func + "/subclass", "1")
        write_file(func + "/report_length", "8")
        with open(func + "/report_desc", "wb") as f:
            f.write(REPORT_DESC)
        link = GADGET_DIR + "/configs/c.1/hid.usb0"
        if not os.path.exists(link):
            os.symlink(func, link)
        write_file(GADGET_DIR + "/UDC", udc)
    except Exception as e:
        return (False, "gadget failed: %s" % e)
    for _ in range(20):
        if os.path.exists(HID_DEV):
            return (True, "HID ready")
        time.sleep(0.1)
    return (False, "no /dev/hidg0")


def gadget_down():
    """Remove the gadget. Safe to call when no gadget exists."""
    try:
        udc_path = GADGET_DIR + "/UDC"
        if os.path.exists(udc_path):
            write_file(udc_path, "")
    except Exception:
        pass
    try:
        link = GADGET_DIR + "/configs/c.1/hid.usb0"
        if os.path.islink(link):
            os.unlink(link)
    except Exception:
        pass
    for path in (
        GADGET_DIR + "/configs/c.1/strings/0x409",
        GADGET_DIR + "/configs/c.1",
        GADGET_DIR + "/functions/hid.usb0",
        GADGET_DIR + "/strings/0x409",
    ):
        try:
            os.rmdir(path)
        except Exception:
            pass
    try:
        os.rmdir(GADGET_DIR)
    except Exception:
        pass


def open_hid():
    return os.open(HID_DEV, os.O_WRONLY)


def send_report(fd, mod, key):
    os.write(fd, bytes([mod & 0xFF, 0, key & 0xFF, 0, 0, 0, 0, 0]))
    time.sleep(0.01)
    os.write(fd, bytes(8))
    time.sleep(0.01)
