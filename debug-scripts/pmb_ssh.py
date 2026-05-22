#!/usr/bin/env python3
"""SSH into pmOS device and run diagnostics."""
import pexpect, sys

child = pexpect.spawn(
    "ssh",
    ["-o", "StrictHostKeyChecking=no", "-o", "PasswordAuthentication=yes",
     "user@172.16.42.1"],
    timeout=15, encoding="utf-8", codec_errors="replace"
)
child.logfile_read = sys.stdout

idx = child.expect(["password:", "\\$", "#", pexpect.EOF, pexpect.TIMEOUT])
if idx == 0:
    child.sendline("1234")
    child.expect(["\\$", "#"], timeout=10)

cmds = [
    "ls /dev/fb* /dev/dri/ 2>&1",
    "rc-status 2>/dev/null | head -40",
    "dmesg | grep -i 'fb\\|drm\\|mdp\\|display\\|msm_fb' | tail -20",
    "cat /var/log/tinydm.log 2>/dev/null | tail -30",
    "journalctl -b --no-pager -n 50 2>/dev/null | grep -i 'phosh\\|display\\|wayland\\|drm' | tail -20",
    "exit",
]
for cmd in cmds:
    print(f"\n=== {cmd} ===", flush=True)
    child.sendline(cmd)
    child.expect(["\\$", "#", pexpect.EOF, pexpect.TIMEOUT], timeout=15)

child.wait()
