#!/bin/bash
# Custom sudo wrapper for pmbootstrap — reads password from SUDO_PASS env var
echo "$SUDO_PASS" | sudo -S "$@" 2>/dev/null
