#!/usr/bin/env bash
# The input is a macOS sample photo (Apple's, so it is not redistributed here).
# On a Mac, convert it from the system library into the working folder.
set -eu
sips -s format png "/Library/User Pictures/Fun/Gingerbread Man.heic" --out "gingerbread-man.png" >/dev/null
