# postmarketOS on Samsung Galaxy S4 GT-I9505 (samsung-jflte)

Full working setup: kernel 3.4 · OpenRC · X11 fbdev · openbox · touch keyboard

---

## What this repo contains

| Path | Purpose |
|------|---------|
| `boot-fix/patch_initfs_dm.py` | Patches pmbootstrap initramfs: replaces `losetup` with `dmsetup` for kernel 3.4 compatibility |
| `x11-fix/fix_fb.c` | LD_PRELOAD shim that fixes xorg-server 21.1.22 fbdevhw probe on virtual framebuffers |
| `pmbootstrap/pmbootstrap_v3.cfg` | Tested pmbootstrap config (device=samsung-jflte, kernel=downstream, systemd=never) |
| `lk2nd/lk2nd.img` | Pre-built lk2nd bootloader image for MSM8960 (GT-I9505) |
| `on-device/` | Config files that go onto the running device |
| `debug-scripts/` | SSH/telnet helper scripts used during bring-up |

---

## Quick reference — device details

| Item | Value |
|------|-------|
| Device | Samsung Galaxy S4 GT-I9505 (samsung-jflte) |
| SoC | Qualcomm APQ8064 / MSM8960 (Snapdragon 600) |
| Kernel | 3.4.113-Lineage (downstream) |
| Init system | OpenRC (systemd requires kernel 4+) |
| SSH | `ssh user@172.16.42.1` password `1234` (USB RNDIS) |
| Display | `/dev/fb0` msmfb44_80901 · 1080×1920 · 32bpp |
| Touch | libinput · `/dev/input/event3` (sec_touchscreen) |

---

## Host setup

```bash
# 1. Clone repos
git clone https://github.com/AlaAlamareen/samsung-jflte-pmos.git
git clone https://gitlab.postmarketos.org/postmarketOS/pmbootstrap.git
git clone https://github.com/msm8916-mainline/lk2nd.git lk2nd-jflte

# 2. Install pmbootstrap
cd pmbootstrap && pip3 install --user -e . && cd ..

# 3. Copy device config
mkdir -p ~/.config
cp samsung-jflte-pmos/pmbootstrap/pmbootstrap_v3.cfg ~/.config/

# 4. Install build tools
sudo apt install gcc-arm-none-eabi python3-pip adb fastboot \
                 arm-linux-gnueabihf-gcc
```

---

## Build flow

### A. Build & flash pmbootstrap image

```bash
# Init work directory (reads ~/.config/pmbootstrap_v3.cfg)
pmbootstrap init

# Apply the kernel 3.4 initramfs patch (replaces losetup with dmsetup)
python3 samsung-jflte-pmos/boot-fix/patch_initfs_dm.py

# Build and flash
pmbootstrap install
pmbootstrap flasher flash_rootfs
pmbootstrap flasher flash_kernel
```

> **Why the boot fix?**  
> The pmbootstrap initramfs uses `losetup` to attach the root filesystem image.
> Kernel 3.4 does not support the `losetup` ioctl used by busybox's version —
> it fails silently and the rootfs never mounts. `patch_initfs_dm.py` replaces
> the losetup call with `dmsetup` (device-mapper), which works on 3.4.

### B. Build lk2nd (optional — pre-built image in `lk2nd/lk2nd.img`)

```bash
cd lk2nd-jflte
make TOOLCHAIN_PREFIX=arm-none-eabi- msm8960
# output: build-lk2nd-msm8960/lk2nd.img
```

Flash lk2nd to the BOOT partition (it chainloads the real kernel):
```bash
fastboot flash boot lk2nd.img
```

### C. Build the X11 LD_PRELOAD fix (fix_fb_readlink.so)

```bash
arm-linux-gnueabihf-gcc \
  -shared -fPIC -nostdlib \
  -march=armv7-a -mfloat-abi=hard -mfpu=neon \
  -Os -Wl,--strip-all -Wl,-z,max-page-size=4096 \
  -o fix_fb_readlink.so x11-fix/fix_fb.c \
  -Wl,-soname,fix_fb_readlink.so

scp fix_fb_readlink.so user@172.16.42.1:/usr/local/lib/
```

---

## On-device setup (after first boot via SSH)

```bash
# 1. Add user to required groups
sudo adduser user video
sudo adduser user input

# 2. Install X11 stack
sudo apk add xorg-server xf86-video-fbdev xf86-input-libinput \
             xinit openbox xterm tint2 pcmanfm lxterminal matchbox-keyboard

# 3. Free locales/man to reclaim ~40 MB (555 MB root partition is tight)
sudo find /usr/share/locale -name '*.mo' -delete
sudo find /usr/share/man -type f -delete
sudo apk fix

# 4. Install the X11 fix shim (built on host, step C above)
sudo cp fix_fb_readlink.so /usr/local/lib/

# 5. Install config files
sudo cp on-device/xorg.conf /etc/X11/xorg.conf

sudo tee /etc/X11/Xwrapper.config << 'EOF'
allowed_users=anybody
needs_root_rights=yes
EOF

sudo cp on-device/xsession-start /usr/local/bin/xsession-start
sudo chmod +x /usr/local/bin/xsession-start

sudo cp on-device/xsession-openrc /etc/init.d/xsession
sudo chmod +x /etc/init.d/xsession
sudo rc-update add xsession default

cp on-device/xinitrc ~/.xinitrc
chmod +x ~/.xinitrc

mkdir -p ~/.config/openbox
cp on-device/openbox-autostart ~/.config/openbox/autostart

# 6. Start X
sudo rc-service xsession start
```

---

## X11 root cause & fix explained

**Problem:** xorg-server 21.1.22 changed `fbdevhw.c` to call  
`readlink("/sys/class/graphics/fb0/device/subsystem")` to detect whether the  
framebuffer belongs to a PCI device. On kernel 3.4 the MSM framebuffer lives  
at `/devices/virtual/graphics/fb0` with no `/device` subdirectory in sysfs,  
so `readlink` returns `ENOENT` → fbdev probe fails → *"no screens found"*.

**Fix:** `fix_fb.c` is a tiny LD_PRELOAD library (4.8 KB, zero libc deps) that  
intercepts that specific `readlink` call and returns `/sys/bus/platform`, which  
doesn't contain `"pci"` so the check passes and X starts normally.

**Why run as root?** `Xorg.wrap` is setuid. When a non-root user runs `startx`,  
the dynamic linker sees `ruid ≠ euid` and silently ignores `LD_PRELOAD`. Running  
via `sudo` makes `ruid = euid = 0` throughout the exec chain, so the shim loads.

---

## Desktop layout

```
┌────────────────────────────────┐
│  openbox window manager        │
│  pcmanfm desktop (dark blue)   │
│                                │
│  windows open here             │
│                                │
│                                │
├────────────────────────────────┤  ← tint2 panel (60px, bottom)
│ [tasks...]          [HH:MM]    │
└────────────────────────────────┘
```

- **Right-click desktop** → menu (Terminal / Files / Show Keyboard / Restart)
- **Super+k** → toggle matchbox-keyboard on-screen keyboard
- **Super+t** → new terminal (lxterminal)
- **Super+f** → file manager (pcmanfm)
- **Alt+F4** → close window

---

## pmbootstrap config

```ini
[pmbootstrap]
device   = samsung-jflte
hostname = samsung-jflte
kernel   = downstream
systemd  = never          # systemd requires kernel 4+; use OpenRC
timezone = Asia/Amman
```

---

## Disk space notes

The internal root partition is only 555 MB. After a full X11 install the  
partition reaches ~98% capacity. Workaround: migrate root to the SD card  
(see issue tracker / future work) or delete locales and man pages as shown  
in the on-device setup steps above.

---

## References

- [postmarketOS wiki — samsung-jflte](https://wiki.postmarketos.org/wiki/Samsung_Galaxy_S4_(samsung-jflte))
- [lk2nd](https://github.com/msm8916-mainline/lk2nd)
- [pmbootstrap](https://gitlab.postmarketos.org/postmarketOS/pmbootstrap)
