#!/usr/bin/env python3
"""Check if pmOS booted past initramfs."""
import pexpect, sys, time

child = pexpect.spawn("telnet", ["172.16.42.1"], timeout=20,
                      encoding="utf-8", codec_errors="replace")
child.logfile_read = sys.stdout
child.expect(["~ #", "login:", pexpect.EOF, pexpect.TIMEOUT], timeout=15)

cmds = [
    "tail -30 /pmOS_init.log",
    "ls /dev/loop* 2>&1",
    "blkid /dev/loop* 2>/dev/null | grep -i 'pmos\\|UUID'",
    "mount | grep -i 'pmos\\|loop\\|mmc'",
]
for cmd in cmds:
    print(f"\n=== {cmd} ===", flush=True)
    child.sendline(cmd)
    child.expect(["~ #", "\\$", "#", pexpect.TIMEOUT], timeout=15)

# If still in initramfs, try to continue boot
print("\n=== attempting pmos_continue_boot ===", flush=True)
child.sendline("pmos_continue_boot")
child.expect(["~ #", pexpect.EOF, pexpect.TIMEOUT], timeout=30)
child.wait()
