# Vertex setup

Target: Raspberry Pi 4 with Raspberry Pi OS and a Waveshare 1.44" LCD HAT.

## One-command install

On the Raspberry Pi, run:

```bash
git clone https://github.com/Amarprojunior125/vertex.git ~/vertex && sudo bash ~/vertex/install.sh
```

The repo is private. When Git asks for a password, use a GitHub personal
access token with `repo` scope. If you use the GitHub CLI, run:

```bash
gh repo clone Amarprojunior125/vertex ~/vertex && sudo bash ~/vertex/install.sh
```

The installer:

1. Installs the APT packages.
2. Copies `lcdhat/`, `badusb/scripts/` and `pentest/` to the login user's home.
3. Copies Vertex to `/root/vertex` and runs its installer.
4. Installs the systemd units and helper scripts.
5. Installs Pwnagotchi at `/opt/pwnagotchi` with its venv at `/opt/.pwn` if
   they are missing, then copies the Fennec files and config.
6. Enables and starts `lcd-launcher.service`.

Options: `--display ST7789_240` (or `CARDPUTER_320`) selects another LCD.
`--skip-apt` skips package install. `--skip-pwnagotchi` skips the Pwnagotchi
source install. To update an existing install, run
`sudo bash ~/vertex/install.sh`.

A reboot is recommended after the install. BadUSB OTG is off by default;
see section 5 to enable it.

The manual steps below are for reference. They assume the Pi user is
`amarpi` and the home directory is `/home/amarpi`.

## 1. Packages

```bash
sudo apt update
sudo apt install python3-pil python3-numpy python3-spidev python3-rpi.gpio \
  python3-scapy python3-paramiko tcpdump bettercap
```

Or install from `requirements.txt` into a virtual environment.

> Note: `spidev` and `RPi.GPIO` need the system Python packages on most
> Raspberry Pi OS images.

## 2. Copy the apps

```bash
mkdir -p /home/amarpi/lcdhat /home/amarpi/badusb /home/amarpi/pentest
cp lcdhat/*.py lcdhat/*.sh /home/amarpi/lcdhat/
cp -r badusb/scripts /home/amarpi/badusb/
cp -r pentest/* /home/amarpi/pentest/
sudo mkdir -p /home/amarpi/ethernet_loot /home/amarpi/pentest/loot
```

Make the helper scripts executable:

```bash
chmod +x /home/amarpi/lcdhat/badusb_enable.sh
```

## 3. Systemd units and helpers

```bash
sudo cp pwncfg/*.service /etc/systemd/system/
sudo install -m 0755 pwncfg/bettercap-launcher pwncfg/pwnagotchi-launcher /usr/bin/
sudo install -m 0755 pwncfg/fennec-to-launcher.sh \
  pwncfg/pwn-monstart pwncfg/pwn-monstop \
  pwncfg/vertex-caddy-autoconfig.sh pwncfg/vertex-pin-wifi.sh /usr/local/sbin/
```

Check the paths in the unit files. `WorkingDirectory` and `ExecStart` use
`/home/amarpi`. Edit them if your user name is different.

## 4. Fennec (Pwnagotchi)

1. Copy the Pwnagotchi files from `pwn/` into the Pwnagotchi source tree
   at `/opt/pwnagotchi/pwnagotchi/`:
   * `ui/` files: `fennec.py`, `faces.py`, `fonts.py`, `components.py`,
     `state.py`, `display.py`, `view.py`, `colors.py`
   * `lcdhat.py` into `pwnagotchi/ui/hw/lcdhat.py`
   * `waveshare144lcd.py` into `pwnagotchi/ui/hw/waveshare144lcd.py` and
     `pwnagotchi/ui/hw/waveshare1in44lcd.py`
   * `voice.py` into `pwnagotchi/voice.py`
   * `fennec_buttons.py` into `pwnagotchi/plugins/default/`
2. Copy `pwncfg/config.toml` to `/etc/pwnagotchi/config.toml` and set
   `[main] name` to your Pi hostname. Change the bettercap password from
   the default `pwnagotchi`.
3. Run `sudo systemctl daemon-reload` and
   `sudo systemctl enable --now lcd-launcher.service`.

Fennec runs in **Manual** mode by default (no attacks). The **AI mode**
entry starts Pwnagotchi auto mode with bettercap on the USB Wi-Fi adapter
(`wlan1`). The launcher stops bettercap on exit and restores the adapter.

## 5. BadUSB

BadUSB needs USB-C peripheral mode:

1. Add `dtoverlay=dwc2,dr_mode=peripheral` to `/boot/firmware/config.txt`.
2. Power the Pi from the GPIO 5V pins.
3. Run `sudo /home/amarpi/lcdhat/badusb_enable.sh enable` and reboot.

Plug the USB-C port into the target computer. Use these scripts only on
computers you own or have permission to test.

## 6. Vertex

Vertex is inspired by RaspyJack. Its source files are in `vertex/`.
The one-command installer copies them to `/root/vertex/` and runs
`install_vertex.sh --display ST7735_128` (or the selected display type).
The launcher starts `vertex.service` when you select Vertex. `pwncfg/` also
has the Vertex service files and helper scripts (`vertex-*.service`,
`vertex-caddy-autoconfig.sh`, `vertex-pin-wifi.sh`).

## 7. LCD buttons

| Button | GPIO (BCM) |
|---|---|
| KEY1 | 21 |
| KEY2 | 20 |
| KEY3 | 16 |
| Up | 6 |
| Down | 19 |
| Left | 5 |
| Right | 26 |
| Press | 13 |

## Not verified

* Physical button presses and real LCD pixels on all screens.
* BadUSB real typing into a target computer (OTG mode is off by default).
* Ethernet app on a live `eth0` cable (only veth tests and service start).
* Pentest screens on the real LCD.

## License note

`pwn/` contains modified Pwnagotchi UI files. Pwnagotchi is licensed under
GPL-3.0. Keep the original license and attribution when you redistribute
those files.
