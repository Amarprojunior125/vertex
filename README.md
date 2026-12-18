# Vertex

Raspberry Pi 4 Waveshare LCD security toolkit.

<p align="center">
  <img src="assets/logo.png" alt="Vertex logo" width="280">
</p>

<p align="center">
  Follow <a href="https://www.tiktok.com/@ajunior2026">@ajunior2026 on TikTok</a> to support me.
</p>

A Raspberry Pi 4 with a Waveshare 1.44" LCD HAT (128x128) used as a small
on-screen security toolkit. A launcher starts apps on demand with systemd
services, so only one app uses the LCD and GPIO at a time.

![Launcher preview](lcdhat/launcher_preview.png)

## Apps

| App | Service | What it does |
|---|---|---|
| **Vertex** | `vertex.service` | Wi-Fi, NFC/RFID, Sub-GHz, SDR and Bluetooth tools with a black/red/white LCD menu and a WebUI. Inspired by RaspyJack. Source files are in `vertex/`. |
| **Fennec** | `pwnagotchi-manual.service` / `pwnagotchi.service` | Pwnagotchi with an animated 1-bit fox face UI. The mode screen offers **Manual** (no attacks) or **AI mode** (auto mode with bettercap and Wi-Fi attacks). |
| **BadUSB** | `badusb.service` | Lists Ducky Scripts in `badusb/scripts/` and types the chosen script as a USB HID keyboard through the Pi USB-C port. Includes prank scripts and lab-only scripts. |
| **Ethernet** | `ethernet.service` | LAN audit app on `eth0` with Scapy and tcpdump: ARP scan, ARP MITM, packet sniff, DHCP starve. |
| **Pentest** | `pentest.service` | LCD front end for `pentest/penkit.py`: reverse-shell payloads, listener, hash crack helper, authorized login test. |
| **Pi Monitor** | `pi-monitor.service` | Three status pages: system, network, and the state of the LCD services. |

### Fennec (Pwnagotchi) UI

* `pwn/fennec.py` defines 25 moods, each with its own pixel-art animation
  (ear twitch, blink, sparkles, Zzz, hearts, and more).
* `pwn/fennec_buttons.py` uses KEY3 (GPIO 16) to stop Fennec and return to
  the launcher through `pwncfg/fennec-to-launcher.sh`.
* `pwncfg/config.toml` is a Pwnagotchi config for the LCD HAT.

![Fennec preview](pwn/fennec_ui_preview.png)

### Controls

All buttons are on the Waveshare 1.44" LCD HAT and are active low:
KEY1=GPIO21, KEY2=GPIO20, KEY3=GPIO16, joystick up=GPIO6, down=GPIO19,
left=GPIO5, right=GPIO26, press=GPIO13.

In general: UP/DOWN/LEFT/RIGHT move, press or KEY1 selects, KEY3 goes back
or exits to the launcher.

## Repo layout

```
install.sh       One-command installer for the whole toolkit
assets/          Logo image
lcdhat/          LCD launcher and apps (including Vertex splash and old UI files)
pwn/             Fennec (Pwnagotchi) UI files and KEY3 plugin
vertex/          Vertex app source, WebUI, payloads and assets
pentest/         penkit.py CLI and notes
pwncfg/          systemd unit files, config and helper scripts
badusb/scripts/  Ducky Scripts for the BadUSB app
docs/SETUP.md    Install and setup notes
```

## Quick start

On the Raspberry Pi, run this single command:

```bash
git clone https://github.com/Amarprojunior125/vertex.git ~/vertex && sudo bash ~/vertex/install.sh
```

The repo is public. If you use the GitHub CLI, run this instead:

```bash
gh repo clone Amarprojunior125/vertex ~/vertex && sudo bash ~/vertex/install.sh
```

The installer installs the packages, copies all apps, installs Vertex and
its services, installs Fennec files, enables the LCD launcher, and starts
it. It works with the current login user, not only `amarpi`. To reinstall
or update, run `sudo bash ~/vertex/install.sh`.

It uses the Waveshare 1.44" LCD by default. For another display, add
`--display ST7789_240` or `--display CARDPUTER_320`.

A reboot is recommended after the install. BadUSB OTG is off by default;
see [docs/SETUP.md](docs/SETUP.md) to enable it.

## Notes and limits

* Physical button presses, real LCD output and some app paths are not
  fully verified. See the notes in `docs/SETUP.md`.
* BadUSB needs USB-C peripheral mode and external 5V power on the GPIO
  pins. The enable step has not been run on every setup.
* Vertex is inspired by RaspyJack. Its full source is now in `vertex/`.
* Runtime data from the Pi is not in this repo: loot and captures, logs,
  backups, caches, and secret tokens such as `.webui_token` and the
  Discord webhook. Add them again on the Pi if you need them.

## Disclaimer

This project includes security testing and offensive tools. Use them only
on systems and networks you own or have written permission to test. You
are responsible for how you use these tools. The BadUSB scripts marked
`off_` are for lab and owned computers only.

## License

MIT. See [LICENSE](LICENSE). Fennec files derived from Pwnagotchi keep their
original license. Vertex has its own MIT license in `vertex/LICENSE`.
