#!/bin/sh
# Add the Moon to an Earth that is already installed on the MyDU server of this machine.
#   ./add-moon.sh /path/to/mydu [options]
# The script asks for the construct id of Earth, or takes it from --earth ID.
if [ $# -lt 1 ]; then
    echo "Usage: ./add-moon.sh /path/to/mydu [options]"
    exit 1
fi
exec sh "$(dirname "$0")/install.sh" "$@" --add-moon
