# Vertex setup

Target: Raspberry Pi 4 with Raspberry Pi OS, a Waveshare 1.44" LCD HAT,
and a Pwnagotchi install at `/opt/pwnagotchi` with its venv at `/opt/.pwn`.
The commands below assume the home directory is `/home/amarpi`.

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
sudo cp pwncfg/bettercap-launcher pwncfg/pwnagotchi-launcher \
  pwncfg/fennec-to-launcher.sh /usr/local/sbin/
sudo cp pwncfg/pwn-monstart pwncfg/pwn-monstop \
  pwncfg/vertex-caddy-autoconfig.sh pwncfg/vertex-pin-wifi.sh /usr/local/sbin/
sudo chmod +x /usr/local/sbin/bettercap-launcher \
  /usr/local/sbin/pwnagotchi-launcher /usr/local/sbin/fennec-to-launcher.sh \
  /usr/local/sbin/pwn-monstart /usr/local/sbin/pwn-monstop \
  /usr/local/sbin/vertex-caddy-autoconfig.sh /usr/local/sbin/vertex-pin-wifi.sh
```

Check the paths in the unit files. `WorkingDirectory` and `ExecStart` use
`/home/amarpi`. Edit them if your user name is different.

## 4. Fennec (Pwnagotchi)

1. Copy the Pwnagotchi files from `pwn/` into the Pwnagotchi source tree
   at `/opt/pwnagotchi/pwnagotchi/`:
   * `ui/` files: `fennec.py`, `faces.py`, `fonts.py`, `components.py`,
     `state.py`, `display.py`, `view.py`, `colors.py`,
     `waveshare144lcd.py`
   * `voice.py` into `pwnagotchi/voice.py`
   * `lcdhat.py` into `pwnagotchi/ui/`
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
Copy the folder to `/root/vertex/` and run `sudo bash /root/vertex/install_vertex.sh`,
or follow `vertex/README.md`. The launcher starts `vertex.service` when you
select Vertex. `pwncfg/` also has the Vertex service files and helper
scripts (`vertex-*.service`, `vertex-caddy-autoconfig.sh`, `vertex-pin-wifi.sh`).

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
