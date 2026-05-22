#!/usr/bin/env python3
"""Check device-mapper availability and test direct partition mounting."""
import pexpect, sys

child = pexpect.spawn("telnet", ["172.16.42.1"], timeout=20,
                      encoding="utf-8", codec_errors="replace")
child.logfile_read = sys.stdout
child.expect(["~ #", pexpect.TIMEOUT], timeout=10)

cmds = [
    # Check device mapper
    "ls /dev/mapper/ 2>&1; ls /dev/dm-* 2>&1",
    "dmsetup version 2>&1 || echo 'no dmsetup'",
    "ls /sys/module/dm_mod 2>&1 || ls /proc/modules 2>/dev/null | grep dm",
    # Check if we can load dm module
    "modprobe dm-mod 2>&1; modprobe dm_mod 2>&1; ls /dev/mapper/ 2>&1",
    # Try dmsetup create directly
    # mmcblk0p29 partition 1: start=2048, size=997376 sectors
    "dmsetup create pmOS_boot --table '0 997376 linear /dev/mmcblk0p29 2048' 2>&1",
    "ls /dev/mapper/ 2>&1",
    "blkid /dev/mapper/pmOS_boot 2>&1",
    # Partition 2: start=999424, size=3813376 sectors
    "dmsetup create pmOS_root --table '0 3813376 linear /dev/mmcblk0p29 999424' 2>&1",
    "blkid /dev/mapper/pmOS_root 2>&1",
]
for cmd in cmds:
    print(f"\n=== {cmd} ===", flush=True)
    child.sendline(cmd)
    child.expect(["~ #", pexpect.TIMEOUT], timeout=15)

child.sendline("exit")
child.wait()
