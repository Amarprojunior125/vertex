"""
Vertex helper: ESP32-DIV v2 USB bridge (extended protocol on top of VXC1 v2).

Talks to the DIV bridge firmware over the native USB port (/dev/ttyACM0).
Uses the same COBS framing and VXC1 v2 PING as payloads/_cc1101_usb.py, so
existing Vertex CC1101/SDR payloads keep working unchanged.

Extra commands (0x30+):
  SYS_INFO, LCD_CLEAR/TEXT/BRIGHT, BTN_READ, TOUCH_READ,
  NRF_STATUS/SCAN/XFER, NEOPIXEL, IR_RX/TX, BATTERY
"""

import os
import time
import struct

from payloads import _cc1101_usb as usb

CMD_SYS_INFO   = 0x30
CMD_LCD_CLEAR  = 0x40
CMD_LCD_TEXT   = 0x41
CMD_LCD_BRIGHT = 0x42
CMD_BTN_READ   = 0x44
CMD_TOUCH_READ = 0x45
CMD_NRF_STATUS = 0x50
CMD_NRF_SCAN   = 0x51
CMD_NRF_XFER   = 0x52
CMD_NEOPIXEL   = 0x60
CMD_IR_RX      = 0x61
CMD_IR_TX      = 0x62
CMD_BATTERY    = 0x63

CAP_CC1101   = 0x0001
CAP_NRF24    = 0x0002
CAP_LCD      = 0x0004
CAP_BUTTONS  = 0x0008
CAP_TOUCH    = 0x0010
CAP_IR       = 0x0020
CAP_NEOPIXEL = 0x0040
CAP_BATTERY  = 0x0080
CAP_SD       = 0x0100

DIV_BUTTONS = (
    (0x01, "UP"), (0x02, "DOWN"), (0x04, "LEFT"),
    (0x08, "RIGHT"), (0x10, "OK"),
)


class DivBridge(usb.CC1101Usb):
    """Extended client for the ESP32-DIV bridge firmware."""

    def __init__(self, port, timeout=1.0):
        super().__init__(port, timeout=timeout)
        self.caps = 0
        self.sys = {}
        self._mirror_rows = [None] * 9
        self._btn_prev = set()
        self._btn_last_time = 0.0
        self._btn_last_name = None

    # -- system --

    def sys_info(self):
        d = self._txn(CMD_SYS_INFO)
        if len(d) < 14:
            raise usb.CC1101UsbError("short SYS_INFO")
        proto, fmaj, fmin, board, caps, up, bat, btn, nrf = struct.unpack(
            "<BBBBHIHBB", d[:14])
        self.caps = caps
        self.sys = {
            "proto": proto, "fw": (fmaj, fmin), "board": board,
            "caps": caps, "uptime": up, "battery_mv": bat,
            "buttons": btn, "nrf_present": nrf,
        }
        return self.sys

    def battery_mv(self):
        d = self._txn(CMD_BATTERY)
        if len(d) < 2:
            return 0
        return struct.unpack("<H", d[:2])[0]

    # -- LCD --

    def lcd_clear(self):
        self._txn(CMD_LCD_CLEAR)
        self._mirror_rows = [None] * 9

    def lcd_text(self, row, text):
        text = str(text).encode("ascii", "replace")[:40]
        self._txn(CMD_LCD_TEXT, bytes([row & 0xFF]) + text)

    def lcd_bright(self, value):
        self._txn(CMD_LCD_BRIGHT, bytes([max(0, min(255, int(value)))]))

    def set_screen(self, title, lines, force=False):
        """Mirror a text screen on the DIV 320x240 LCD (title + up to 8 lines)."""
        rows = [str(title)[:22]] + [str(x)[:40] for x in lines]
        rows = (rows + [""] * 9)[:9]
        if force or any(r is None for r in self._mirror_rows):
            self.lcd_clear()
        for i, text in enumerate(rows):
            if force or self._mirror_rows[i] != text:
                self.lcd_text(i, text)
                self._mirror_rows[i] = text

    # -- buttons / touch --

    def buttons(self):
        d = self._txn(CMD_BTN_READ)
        return d[0] if d else 0

    def pressed_names(self):
        m = self.buttons()
        return {name for bit, name in DIV_BUTTONS if m & bit}

    def poll_button(self):
        """Return a DIV button name on a new press (UP/DOWN/LEFT/RIGHT/OK)."""
        cur = self.pressed_names()
        new = cur - self._btn_prev
        self._btn_prev = cur
        if not new:
            return None
        name = next(name for _, name in DIV_BUTTONS if name in new)
        now = time.time()
        if name == self._btn_last_name and (now - self._btn_last_time) < 0.15:
            return None
        self._btn_last_time = now
        self._btn_last_name = name
        return name

    def touch(self):
        d = self._txn(CMD_TOUCH_READ)
        if len(d) < 7:
            return (0, 0, 0, 0)
        pressed, x, y, z = struct.unpack("<BHHH", d[:7])
        return pressed, x, y, z

    # -- nRF24 --

    def nrf_status(self):
        d = self._txn(CMD_NRF_STATUS)
        return list(d[:3])

    def nrf_scan(self, rounds=6):
        d = self._txn(CMD_NRF_SCAN, bytes([max(1, min(50, int(rounds)))]),
                      read_timeout=6.0)
        return list(d[:126]) + [0] * max(0, 126 - len(d))

    def nrf_xfer(self, radio, data):
        d = self._txn(CMD_NRF_XFER, bytes([radio & 0xFF]) + bytes(data))
        return list(d)

    # -- NeoPixel / IR --

    def neopixel(self, index, r, g, b):
        self._txn(CMD_NEOPIXEL, bytes([index & 0xFF, r & 0xFF, g & 0xFF, b & 0xFF]))

    def ir_rx(self, dur_ms=3000, idle_ms=20):
        d = self._txn(CMD_IR_RX, struct.pack("<HB", int(dur_ms), int(idle_ms)),
                      read_timeout=(dur_ms / 1000.0) + 3.0)
        if len(d) < 2:
            return []
        (n,) = struct.unpack("<H", d[:2])
        want = 2 + 2 * n
        if len(d) < want:
            n = (len(d) - 2) // 2
        return list(struct.unpack("<%dH" % n, d[2:2 + 2 * n]))

    def ir_tx(self, durs, khz=38):
        n = len(durs)
        if n == 0:
            return
        payload = struct.pack("<HH", int(khz), n) + struct.pack("<%dH" % n, *[int(x) for x in durs])
        self._txn(CMD_IR_TX, payload, read_timeout=4.0)

    # -- microSD --

    def sd_info(self):
        d = self._txn(0x64)
        if len(d) < 6:
            return {"present": False, "size_mb": 0, "type": 0}
        present = bool(d[0])
        size_mb = struct.unpack("<I", d[1:5])[0]
        return {"present": present, "size_mb": size_mb if present else 0, "type": d[5]}


def candidate_ports():
    """Ports worth probing (same policy as _cc1101_usb)."""
    forced = os.environ.get("VX_DIV_PORT") or os.environ.get("VX_CC1101_USB")
    if forced:
        return [forced]
    return list(usb._candidate_ports())


def detect_div(port=None, timeout=0.8):
    """Return an open DivBridge for a DIV running the bridge firmware, else None."""
    ports = [port] if port else candidate_ports()
    for dev in ports:
        if not dev:
            continue
        try:
            link = DivBridge(dev, timeout=timeout)
        except Exception:
            continue
        proto = None
        for _ in range(2):
            try:
                proto, _fw = link.ping()
                break
            except Exception:
                time.sleep(0.15)
        if proto == usb.PROTO_VER:
            try:
                link.sys_info()
                return link
            except Exception:
                pass
        try:
            link.close()
        except Exception:
            pass
    return None
