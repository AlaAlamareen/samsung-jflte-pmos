#!/usr/bin/env python3
"""Check boot status via telnet."""
import pexpect, sys

child = pexpect.spawn("telnet", ["172.16.42.1"], timeout=20,
                      encoding="utf-8", codec_errors="replace")
child.logfile_read = sys.stdout

idx = child.expect(["~ #", "login:", pexpect.EOF, pexpect.TIMEOUT], timeout=15)

if idx == 1:
    print("\n[FULL BOOT] Got login prompt — system booted past initramfs!", flush=True)
    child.sendline("user")
    child.expect(["[Pp]assword:", pexpect.TIMEOUT], timeout=5)
    child.sendline("1234")
    child.expect(["\\$", "#", pexpect.TIMEOUT], timeout=10)
elif idx == 0:
    print("\n[INITRAMFS] Still in debug shell", flush=True)

cmds = [
    "cat /pmOS_init.log | tail -20",
    "ls /dev/mmcblk0p29* 2>&1",
    "ls /dev/loop* 2>&1",
    "mount | grep pmos",
    "uname -a",
]
for cmd in cmds:
    print(f"\n=== {cmd} ===", flush=True)
    child.sendline(cmd)
    child.expect(["~ #", "\\$", "#", pexpect.TIMEOUT], timeout=15)

child.sendline("exit")
child.wait()
