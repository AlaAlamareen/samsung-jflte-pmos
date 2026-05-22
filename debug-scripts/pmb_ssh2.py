#!/usr/bin/env python3
"""Try SSH with password auth."""
import pexpect, sys, time

# Wait a bit for services to start
time.sleep(5)

child = pexpect.spawn(
    "ssh",
    ["-o", "StrictHostKeyChecking=no",
     "-o", "PasswordAuthentication=yes",
     "-o", "PubkeyAuthentication=no",
     "-o", "ConnectTimeout=10",
     "user@172.16.42.1"],
    timeout=20, encoding="utf-8", codec_errors="replace"
)
child.logfile_read = sys.stdout

idx = child.expect(["[Pp]assword:", "\\$", "#", pexpect.EOF, pexpect.TIMEOUT])
if idx == 0:
    child.sendline("1234")
    idx2 = child.expect(["\\$", "#", "denied", pexpect.EOF, pexpect.TIMEOUT])
    if idx2 in (0, 1):
        print("\n[SSH CONNECTED]", flush=True)
        cmds = [
            "uname -a",
            "rc-status 2>/dev/null | head -30",
            "ls /dev/fb* /dev/dri/ 2>&1",
            "ps aux | grep -E 'phosh|tinydm|weston|display' | grep -v grep",
        ]
        for cmd in cmds:
            print(f"\n=== {cmd} ===", flush=True)
            child.sendline(cmd)
            child.expect(["\\$", "#", pexpect.TIMEOUT], timeout=15)
        child.sendline("exit")
elif idx in (1, 2):
    print("\n[SSH CONNECTED without password]", flush=True)

child.wait()
