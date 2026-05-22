#!/usr/bin/env python3
"""Check loop device filesystems and try manual mount."""
import pexpect, sys

child = pexpect.spawn("telnet", ["172.16.42.1"], timeout=20,
                      encoding="utf-8", codec_errors="replace")
child.logfile_read = sys.stdout
child.expect(["~ #", pexpect.TIMEOUT], timeout=10)

cmds = [
    # Check existing loop devices
    "losetup -a 2>&1",
    # Try blkid on each loop device explicitly
    "blkid /dev/loop1 /dev/loop2 2>&1",
    # Try to read first bytes to check filesystem
    "dd if=/dev/loop1 bs=512 count=8 2>/dev/null | hexdump -C | head -20",
    # Check if the filesystem magic bytes are there (ext4=0x53EF at offset 1080, fat=0xEB at 0)
    "dd if=/dev/loop2 bs=512 count=8 2>/dev/null | hexdump -C | head -20",
    # Check the actual mmcblk0p29 image directly
    "dd if=/dev/mmcblk0p29 bs=512 skip=2048 count=8 2>/dev/null | hexdump -C | head -10",
    # Expected root UUID in hex (5ce6b341-897d-4d80-84c9-594491fa24d9)
    "dd if=/dev/loop2 bs=1 skip=1080 count=2 2>/dev/null | hexdump",
]
for cmd in cmds:
    print(f"\n=== {cmd} ===", flush=True)
    child.sendline(cmd)
    child.expect(["~ #", pexpect.TIMEOUT], timeout=15)

child.sendline("exit")
child.wait()
