#!/usr/bin/env bash
# The input is a macOS sample photo (Apple's, so it is not redistributed here).
# On a Mac, convert it from the system library into the working folder.
set -eu
sips -s format png "/Library/User Pictures/Flowers/Sunflower.heic" --out "sunflower.png" >/dev/null
