#!/usr/bin/env python3
"""Debug loop device readability."""
import pexpect, sys

child = pexpect.spawn("telnet", ["172.16.42.1"], timeout=20,
                      encoding="utf-8", codec_errors="replace")
child.logfile_read = sys.stdout
child.expect(["~ #", pexpect.TIMEOUT], timeout=10)

cmds = [
    # Check dd errors explicitly (no stderr suppression)
    "dd if=/dev/loop1 bs=512 count=1 | hexdump -C | head -5",
    # Check loop device size
    "blockdev --getsize64 /dev/loop1 2>&1",
    # Try cat
    "cat /dev/loop1 | head -c 512 | hexdump -C | head -5",
    # Check permissions
    "ls -la /dev/loop1 /dev/loop2 /dev/mmcblk0p29",
    # Create a fresh loop device right now and immediately test it
    "LOOP=$(losetup --show -f --offset=1048576 --sizelimit=510656512 /dev/mmcblk0p29) && echo loop=$LOOP && dd if=$LOOP bs=512 count=2 | hexdump -C | head -10",
    # Try with O_DIRECT disabled (no extra flags)
    "LOOP2=$(losetup --show -f /dev/mmcblk0p29) && echo loop2=$LOOP2 && dd if=$LOOP2 bs=512 count=2 2>&1 | hexdump -C | head -5",
]
for cmd in cmds:
    print(f"\n=== {cmd} ===", flush=True)
    child.sendline(cmd)
    child.expect(["~ #", pexpect.TIMEOUT], timeout=20)

child.sendline("exit")
child.wait()
