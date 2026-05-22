#!/usr/bin/env python3
"""Telnet into pmOS initramfs shell and diagnose."""
import pexpect, sys

child = pexpect.spawn("telnet", ["172.16.42.1"], timeout=30,
                      encoding="utf-8", codec_errors="replace")
child.logfile_read = sys.stdout

child.expect(["~ #", pexpect.TIMEOUT], timeout=10)

cmds = [
    "cat /pmOS_init.log",
    "ls /dev/mmcblk* 2>&1",
    "blkid 2>&1",
    "pmos_continue_boot",
]
for cmd in cmds:
    print(f"\n=== {cmd} ===", flush=True)
    child.sendline(cmd)
    child.expect(["~ #", pexpect.EOF, pexpect.TIMEOUT], timeout=30)

child.wait()
