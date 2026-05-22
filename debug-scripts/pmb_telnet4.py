#!/usr/bin/env python3
"""Get full init log and check loop devices."""
import pexpect, sys

child = pexpect.spawn("telnet", ["172.16.42.1"], timeout=20,
                      encoding="utf-8", codec_errors="replace")
child.logfile_read = sys.stdout
child.expect(["~ #", pexpect.TIMEOUT], timeout=10)

cmds = [
    "cat /pmOS_init.log",
    "for i in /dev/loop[0-7]; do echo -n \"$i: \"; losetup $i 2>&1; done",
    "fdisk -l /dev/mmcblk0p29 2>&1",
    # Try manually with losetup without -P
    "losetup --show -f /dev/mmcblk0p29 2>&1",
    "ls /dev/loop* 2>&1",
    # Try partx to create partition nodes
    "partx -a /dev/loop0 2>&1 && ls /dev/loop0p* 2>&1",
]
for cmd in cmds:
    print(f"\n=== {cmd} ===", flush=True)
    child.sendline(cmd)
    child.expect(["~ #", pexpect.TIMEOUT], timeout=15)

child.sendline("exit")
child.wait()
