#!/usr/bin/env python3
"""Run pmbootstrap install --no-fde for samsung-jflte non-interactively.

Usage:
    SUDO_PASS=yourpassword python3 /home/alaa/pmb_install.py
Or just run it and it will prompt for the password:
    python3 /home/alaa/pmb_install.py
"""
import getpass
import os
import sys
import pexpect

# Get sudo password
sudo_pass = os.environ.get("SUDO_PASS")
if not sudo_pass:
    sudo_pass = getpass.getpass("Sudo password (for chroot operations): ")

# Point pmbootstrap to our sudo wrapper that feeds the password automatically
os.environ["PMB_SUDO"] = "/home/alaa/pmb_sudo_wrapper.sh"
os.environ["SUDO_PASS"] = sudo_pass

USER_PASS = "1234"  # password for the 'user' account on the device

print("[*] Starting pmbootstrap install --no-fde for samsung-jflte", flush=True)
print("[*] This will take 30-90 minutes depending on your CPU", flush=True)
print("[*] Streaming output below...\n", flush=True)

child = pexpect.spawn(
    "python3",
    [
        "/home/alaa/pmbootstrap/pmbootstrap.py",
        "-y",
        "install",
        "--no-fde",
        f"--password={USER_PASS}",
    ],
    # 2-hour total timeout; each expect() call gets this many seconds of silence
    timeout=7200,
    encoding="utf-8",
    codec_errors="replace",
    env=os.environ,
)
child.logfile_read = sys.stdout

# The only patterns we need to watch for — everything else streams as output
PATTERNS = [
    r"\[sudo\] password",        # 0 — sudo fallback (wrapper should handle, but just in case)
    r"\*\*\* FLASHING INFORMATION \*\*\*",  # 1 — install complete
    pexpect.EOF,                 # 2 — process exited
    pexpect.TIMEOUT,             # 3 — 2h of silence = something's wrong
]

exit_code = 0
try:
    while True:
        idx = child.expect(PATTERNS)
        if idx == 0:
            sys.stderr.write("\n[wrapper miss] sending sudo password directly\n")
            child.sendline(sudo_pass)
        elif idx == 1:
            print("\n\n[SUCCESS] Install complete! See flashing instructions above.", flush=True)
            # Drain remaining output then break
            try:
                child.expect(pexpect.EOF, timeout=30)
            except Exception:
                pass
            break
        elif idx == 2:
            print("\n[EOF] Process ended", flush=True)
            break
        elif idx == 3:
            print("\n[ERROR] No output for 2 hours — something hung.", flush=True)
            exit_code = 1
            break
except Exception as e:
    print(f"\n[ERROR] {e}", flush=True)
    exit_code = 1

child.wait()
rc = child.exitstatus if child.exitstatus is not None else exit_code
print(f"\nExit code: {rc}", flush=True)
sys.exit(rc)
