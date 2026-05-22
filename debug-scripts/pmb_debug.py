#!/usr/bin/env python3
"""Full debug session in initramfs shell."""
import pexpect, sys

child = pexpect.spawn("telnet", ["172.16.42.1"], timeout=20,
                      encoding="utf-8", codec_errors="replace")
child.logfile_read = sys.stdout
child.expect(["~ #", pexpect.TIMEOUT], timeout=10)

cmds = [
    # Full init log
    "cat /pmOS_init.log",
    # What loop devices exist and what they contain
    "losetup -a 2>&1",
    # Try the losetup manually to see what happens
    "losetup --show -f --offset=1048576 --sizelimit=510916608 /dev/mmcblk0p29 2>&1",
    "losetup --show -f --offset=511704064 /dev/mmcblk0p29 2>&1",
    "losetup -a 2>&1",
    # Check UUIDs
    "blkid 2>&1 | grep -v 'mmcblk0p[0-9]\\+:.*PARTUUID'",
    # Grep cmdline for expected UUIDs
    "cat /proc/cmdline | tr ' ' '\\n' | grep pmos",
]
for cmd in cmds:
    print(f"\n=== {cmd} ===", flush=True)
    child.sendline(cmd)
    child.expect(["~ #", pexpect.TIMEOUT], timeout=20)

child.sendline("exit")
child.wait()
