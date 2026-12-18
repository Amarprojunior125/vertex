import logging
import subprocess
import threading
import time

import pwnagotchi.plugins as plugins


class FennecButtons(plugins.Plugin):
    __author__ = 'fennec'
    __version__ = '1.1.0'
    __license__ = 'GPL3'
    __description__ = 'KEY3 (GPIO 16) returns Fennec to the LCD launcher'

    def __init__(self):
        self._gpio = None
        self._pin = 16
        self._stop = False
        self._thread = None

    def on_loaded(self):
        logging.info("[fennec_buttons] loaded")
        try:
            import RPi.GPIO as GPIO
        except Exception as e:
            logging.error("[fennec_buttons] GPIO unavailable: %s" % e)
            return
        self._gpio = GPIO
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        GPIO.setup(self._pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        self._stop = False
        self._thread = threading.Thread(target=self._watch, name='fennec_buttons')
        self._thread.daemon = True
        self._thread.start()
        logging.info("[fennec_buttons] KEY3 on GPIO %d -> back to launcher" % self._pin)

    def _watch(self):
        prev = 1
        last = 0.0
        while not self._stop:
            time.sleep(0.03)
            try:
                now = self._gpio.input(self._pin)
            except Exception:
                continue
            if prev == 1 and now == 0:
                t = time.time()
                if t - last > 0.35:
                    last = t
                    self._pressed(self._pin)
            prev = now

    def _pressed(self, channel):
        logging.info("[fennec_buttons] KEY3 pressed, back to launcher")
        try:
            subprocess.Popen([
                "/usr/bin/systemd-run", "--no-block", "--collect",
                "--unit=fennec-back-launcher",
                "/usr/local/sbin/fennec-to-launcher.sh",
            ], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL)
        except Exception as e:
            logging.error("[fennec_buttons] failed to start launcher: %s" % e)

    def on_unload(self, ui=None):
        self._stop = True
