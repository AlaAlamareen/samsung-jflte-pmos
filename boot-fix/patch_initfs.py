#!/usr/bin/env python3
"""Patch init_functions.sh to use offset-based loop devices for kernel 3.4 compatibility."""
import sys

path = "/home/alaa/.local/var/pmbootstrap/chroot_native/mnt/rootfs_samsung-jflte/usr/share/initramfs/init_functions.sh"

with open(path, "r") as f:
    content = f.read()

old = """\t\t\t\techo "Mount subpartitions of $partition"
\t\t\t\tSUBPARTITION_DEV="$partition"
\t\t\t\t# shellcheck disable=SC2086
\t\t\t\tSUBPARTITION_LOOP="$(losetup $losetup_args "$partition")"
\t\t\t\tif [ -z "$SUBPARTITION_LOOP" ]; then
\t\t\t\t\techo "WARNING: failed to create loop device for $partition"
\t\t\t\t\tSUBPARTITION_DEV=""
\t\t\t\t\tcontinue
\t\t\t\tfi"""

new = """\t\t\t\techo "Mount subpartitions of $partition"
\t\t\t\tSUBPARTITION_DEV="$partition"
\t\t\t\t# Create base loop device without -P (not supported on kernel 3.4)
\t\t\t\tSUBPARTITION_LOOP="$(losetup --show -f "$partition")"
\t\t\t\tif [ -z "$SUBPARTITION_LOOP" ]; then
\t\t\t\t\techo "WARNING: failed to create loop device for $partition"
\t\t\t\t\tSUBPARTITION_DEV=""
\t\t\t\t\tcontinue
\t\t\t\tfi
\t\t\t\t# Manually create offset-based loop devices for each sub-partition
\t\t\t\t# (kernel 3.4 does not support losetup -P partition scanning)
\t\t\t\t_ss=512
\t\t\t\tfdisk -l "$partition" 2>/dev/null | awk '/^ +[0-9]/{print $2, $3}' | \\
\t\t\t\t\twhile read -r _s _e; do
\t\t\t\t\t\tlosetup --show -f \\
\t\t\t\t\t\t\t--offset="$(( _s * _ss ))" \\
\t\t\t\t\t\t\t--sizelimit="$(( (_e - _s + 1) * _ss ))" \\
\t\t\t\t\t\t\t"$partition" >/dev/null 2>&1
\t\t\t\t\tdone"""

if old not in content:
    print("ERROR: old string not found in file!", file=sys.stderr)
    # Show what we expect vs what's there
    print("Expected to find:", repr(old[:100]), file=sys.stderr)
    sys.exit(1)

content = content.replace(old, new)
with open(path, "w") as f:
    f.write(content)

print("Patched successfully.")
