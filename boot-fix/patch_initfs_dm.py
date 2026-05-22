#!/usr/bin/env python3
"""
Patch init_functions.sh to use device-mapper (dmsetup) instead of losetup
for sub-partition mounting. kernel 3.4 loop devices with block device backends
give I/O errors; dm-linear maps sectors directly without loop involvement.

Also adds /usr/sbin/dmsetup to the initramfs files list.
Works with both the original upstream format and the previously-patched format.
"""
import sys

INIT_FUNCTIONS = (
    "/home/alaa/.local/var/pmbootstrap/chroot_native/mnt/rootfs_samsung-jflte"
    "/usr/share/initramfs/init_functions.sh"
)
MKINITFS_FILES_INSTALLED = (
    "/home/alaa/.local/var/pmbootstrap/chroot_native/mnt/rootfs_samsung-jflte"
    "/usr/share/mkinitfs/files/00-initramfs-base.files"
)
MKINITFS_FILES_PMAPORTS = (
    "/home/alaa/.local/var/pmbootstrap/cache_git/pmaports/main"
    "/postmarketos-initramfs/00-initramfs-base.files"
)

# ── 1. Patch init_functions.sh ────────────────────────────────────────────────

# The upstream block to replace (from pmaports, with losetup $losetup_args)
OLD_BLOCK_UPSTREAM = """\
				echo "Mount subpartitions of $partition"
				SUBPARTITION_DEV="$partition"
				# shellcheck disable=SC2086
				SUBPARTITION_LOOP="$(losetup $losetup_args "$partition")"
				if [ -z "$SUBPARTITION_LOOP" ]; then
					echo "WARNING: failed to create loop device for $partition"
					SUBPARTITION_DEV=""
					continue
				fi
				# Ensure that this was the *correct* subpartition
				# Some devices have mmc partitions that appear to have
				# subpartitions, but aren't our subpartition.
				find_root_partition
				if [ -n "$PMOS_ROOT" ]; then
					break
				fi
				[ -n "$SUBPARTITION_LOOP" ] && losetup -d "$SUBPARTITION_LOOP"
				SUBPARTITION_DEV=""
				SUBPARTITION_LOOP=""\
"""

# Previously-patched block (from earlier in this session)
OLD_BLOCK_PATCHED = """\
				echo "Mount subpartitions of $partition"
				SUBPARTITION_DEV="$partition"
				# Create base loop device without -P (not supported on kernel 3.4)
				SUBPARTITION_LOOP="$(losetup --show -f "$partition")"
				if [ -z "$SUBPARTITION_LOOP" ]; then
					echo "WARNING: failed to create loop device for $partition"
					SUBPARTITION_DEV=""
					continue
				fi
				# Manually create offset-based loop devices for each sub-partition
				# (kernel 3.4 does not support losetup -P partition scanning)
				_ss=512
				fdisk -l "$partition" 2>/dev/null | awk '/^ +[0-9]/{print $2, $3}' | \\
					while read -r _s _e; do
						losetup --show -f \\
							--offset="$(( _s * _ss ))" \\
							--sizelimit="$(( (_e - _s + 1) * _ss ))" \\
							"$partition" >/dev/null 2>&1
					done
				# Ensure that this was the *correct* subpartition
				# Some devices have mmc partitions that appear to have
				# subpartitions, but aren't our subpartition.
				find_root_partition
				if [ -n "$PMOS_ROOT" ]; then
					break
				fi
				[ -n "$SUBPARTITION_LOOP" ] && losetup -d "$SUBPARTITION_LOOP"
				SUBPARTITION_DEV=""
				SUBPARTITION_LOOP=""\
"""

NEW_BLOCK = """\
				echo "Mount subpartitions of $partition"
				SUBPARTITION_DEV="$partition"
				# Use device-mapper linear to map sub-partitions directly.
				# kernel 3.4 loop devices give I/O errors with block device backends.
				local _dm_names _dm_i _dm_tmpf _dm_name _dm_size _s _e
				_dm_names=""
				_dm_i=0
				_dm_tmpf="/tmp/_pmos_fdisk_$$"
				# Parse fdisk output - handles both space-padded and device-path formats.
				# Space-padded:  "   1     2048   999423  ..."  -> $2=start, $3=end
				# Device-path:   "/dev/mmcblk0p29p1   2048  999423  ..."  -> $2=start, $3=end
				# Device+boot:   "/dev/mmcblk0p29p1 *  2048  999423  ..."  -> $3=start, $4=end
				fdisk -l "$partition" 2>/dev/null | \
					grep -E '^ +[0-9]|^'"$partition" | \
					awk '{ if ($2 == "*") print $3,$4; else print $2,$3 }' > "$_dm_tmpf"
				while IFS=' ' read -r _s _e; do
					_dm_name="pmos_sub_${_dm_i}"
					_dm_size=$(( _e - _s + 1 ))
					if dmsetup create "$_dm_name" --table "0 ${_dm_size} linear ${partition} ${_s}" 2>/dev/null; then
						_dm_names="$_dm_names $_dm_name"
					fi
					_dm_i=$(( _dm_i + 1 ))
				done < "$_dm_tmpf"
				rm -f "$_dm_tmpf"
				if [ -z "$_dm_names" ]; then
					echo "WARNING: failed to create dm devices for $partition"
					SUBPARTITION_DEV=""
					continue
				fi
				# Ensure that this was the *correct* subpartition.
				# Some devices have mmc partitions that appear to have
				# subpartitions, but aren't our subpartition.
				find_root_partition
				if [ -n "$PMOS_ROOT" ]; then
					break
				fi
				for _dm_name in $_dm_names; do
					dmsetup remove "$_dm_name" 2>/dev/null || true
				done
				SUBPARTITION_DEV=""
				SUBPARTITION_LOOP=""\
"""

with open(INIT_FUNCTIONS, "r") as f:
    content = f.read()

patched = False
for old_block in (OLD_BLOCK_UPSTREAM, OLD_BLOCK_PATCHED):
    if old_block in content:
        content = content.replace(old_block, NEW_BLOCK, 1)
        patched = True
        break

if not patched:
    print("ERROR: no known losetup block found in init_functions.sh")
    print("Lines around 'Mount subpartitions':")
    for i, line in enumerate(content.splitlines()):
        if "Mount subpartitions of" in line or "losetup" in line:
            start = max(0, i - 2)
            for j, l in enumerate(content.splitlines()[start:start+10], start):
                print(f"  {j+1}: {l}")
            break
    sys.exit(1)

with open(INIT_FUNCTIONS, "w") as f:
    f.write(content)
print("OK patched init_functions.sh: losetup -> dmsetup")

# Also remove --direct-io=on from losetup_args line (not needed, but harmless to be safe)
content_check = open(INIT_FUNCTIONS).read()
if '--direct-io=on' in content_check:
    with open(INIT_FUNCTIONS, "w") as f:
        f.write(content_check.replace('--direct-io=on', '').replace('--show -Pf ', '--show -Pf'))
    print("  (also removed --direct-io=on from losetup_args)")

# ── 2. Add dmsetup to initramfs files lists ───────────────────────────────────

for path in (MKINITFS_FILES_INSTALLED, MKINITFS_FILES_PMAPORTS):
    try:
        with open(path, "r") as f:
            fc = f.read()
        if "/usr/sbin/dmsetup" not in fc:
            fc = fc.replace("/usr/sbin/losetup\n", "/usr/sbin/losetup\n/usr/sbin/dmsetup\n")
            with open(path, "w") as f:
                f.write(fc)
            print(f"OK added dmsetup to {path}")
        else:
            print(f"   dmsetup already in {path}")
    except FileNotFoundError:
        print(f"   (not found, skipping) {path}")
