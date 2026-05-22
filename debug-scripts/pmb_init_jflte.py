#!/usr/bin/env python3
"""Drive pmbootstrap init non-interactively for samsung-jflte."""
import getpass
import pexpect
import sys

TIMEOUT = 300  # git clone / chroot init can be slow

# Prompt for sudo password upfront so we can handle it in the script
sudo_password = getpass.getpass("Enter your sudo password (needed for chroot setup): ")

child = pexpect.spawn(
    "python3",
    ["/home/alaa/pmbootstrap/pmbootstrap.py", "-y", "init"],
    timeout=TIMEOUT,
    encoding="utf-8",
    codec_errors="replace",
)
child.logfile_read = sys.stdout

# Pattern list — order matters only within a single expect() call
PATTERNS = [
    r"Work path.*:",           # 0
    r"pmaports path.*:",       # 1
    r"Channel.*:",             # 2
    r"Vendor.*:",              # 3
    r"Device codename.*:",     # 4
    r"Kernel.*:",              # 5
    r"Username.*:",            # 6
    r"Provider.*:",            # 7  (repeats for each provider select)
    r"User interface.*:",      # 8
    r"Install systemd\?.*:",   # 9
    r"Extra packages.*:",      # 10
    r"Locale.*:",              # 11
    r"Hostname.*:",            # 12
    r"\[sudo\] password",      # 13  sudo prompt
    r"(?i)saving config",      # 14  done
    pexpect.EOF,               # 15
    pexpect.TIMEOUT,           # 16
]

def send(s=""):
    sys.stderr.write(f"\n>>> {s!r}\n")
    child.sendline(s)

try:
    while True:
        idx = child.expect(PATTERNS)

        if idx == 0:
            send()                 # work path — accept default
        elif idx == 1:
            send()                 # pmaports path — accept default
        elif idx == 2:
            send("edge")
        elif idx == 3:
            send("samsung")
        elif idx == 4:
            send("jflte")
        elif idx == 5:
            send("downstream")
        elif idx == 6:
            send("user")
        elif idx == 7:
            send()                 # provider — accept default (runs multiple times)
        elif idx == 8:
            send("phosh")
        elif idx == 9:
            send()                 # systemd — accept default
        elif idx == 10:
            send("none")
        elif idx == 11:
            send()                 # locale — accept default
        elif idx == 12:
            send()                 # hostname — accept default
        elif idx == 13:
            send(sudo_password)    # sudo password
        elif idx == 14:
            print("\n[DONE] pmbootstrap init completed!", file=sys.stderr)
            break
        elif idx == 15:
            print("\n[EOF] Process ended", file=sys.stderr)
            break
        elif idx == 16:
            print(f"\n[TIMEOUT] before={child.before!r}", file=sys.stderr)
            sys.exit(1)

except Exception as e:
    print(f"\n[ERROR] {e}", file=sys.stderr)
    print(f"before={child.before!r}", file=sys.stderr)
    sys.exit(1)

child.wait()
rc = child.exitstatus
print(f"\nExit code: {rc}", file=sys.stderr)
sys.exit(rc or 0)
