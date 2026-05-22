#!/usr/bin/env python3
"""Try to manually mount pmOS rootfs sub-partitions and continue boot."""
import pexpect, sys, time

time.sleep(3)
child = pexpect.spawn("telnet", ["172.16.42.1"], timeout=20,
                      encoding="utf-8", codec_errors="replace")
child.logfile_read = sys.stdout

idx = child.expect(["~ #", pexpect.EOF, pexpect.TIMEOUT], timeout=15)
if idx != 0:
    print("\n[Cannot connect - device may have rebooted]", flush=True)
    sys.exit(1)

cmds = [
    # Check what block devices and tools are available
    "ls /dev/mmcblk0p29* 2>&1",
    "which kpartx dmsetup partx 2>&1",
    # Try kpartx to map sub-partitions
    "kpartx -a /dev/mmcblk0p29 2>&1 && sleep 1 && ls /dev/mapper/ 2>&1",
    # If kpartx not available, try partx
    "partx -a /dev/mmcblk0p29 2>&1 && sleep 1 && ls /dev/mmcblk0p29* 2>&1",
    # Check UUIDs from cmdline to find root partition
    "cat /proc/cmdline | tr ' ' '\\n' | grep pmos",
    # blkid to find partitions by UUID
    "blkid /dev/mmcblk0p29* /dev/mapper/* 2>/dev/null",
]

for cmd in cmds:
    print(f"\n=== {cmd} ===", flush=True)
    child.sendline(cmd)
    child.expect(["~ #", pexpect.EOF, pexpect.TIMEOUT], timeout=15)

child.sendline("exit")
child.wait()
