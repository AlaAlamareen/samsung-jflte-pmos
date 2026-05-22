#!/usr/bin/env python3
"""Telnet into pmOS device and run diagnostics."""
import pexpect, sys

child = pexpect.spawn("telnet", ["172.16.42.1"], timeout=15,
                      encoding="utf-8", codec_errors="replace")
child.logfile_read = sys.stdout

# Handle login
idx = child.expect(["login:", "\\$", "#", "password:", pexpect.EOF, pexpect.TIMEOUT])
if idx == 0:
    child.sendline("user")
    idx2 = child.expect(["Password:", "password:", "\\$", "#", pexpect.TIMEOUT])
    if idx2 in (0, 1):
        child.sendline("1234")
        child.expect(["\\$", "#"], timeout=10)

cmds = [
    "uname -a",
    "ls /dev/fb* 2>&1; ls /dev/dri/ 2>&1",
    "rc-status 2>/dev/null | head -40",
    "dmesg | grep -i 'fb\\|drm\\|mdp\\|msm_fb\\|display' | tail -20",
    "cat /var/log/tinydm.log 2>/dev/null | tail -20",
    "cat /var/log/phosh.log 2>/dev/null | tail -20",
]
for cmd in cmds:
    print(f"\n=== {cmd} ===", flush=True)
    child.sendline(cmd)
    child.expect(["\\$", "#", pexpect.TIMEOUT], timeout=15)

child.sendline("exit")
child.wait()
