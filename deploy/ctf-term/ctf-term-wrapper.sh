#!/bin/bash
# Login shell for the unprivileged "ctfterm" system account (see deploy/README.md).
# It is the ONLY thing that account can run: its login shell IS this script, so a
# connection to it can never become a real shell on this host. All it does is exec
# ssh into the Arpanet wargame container, exactly like a player's own terminal would.
set -euo pipefail

cat <<'BANNER'
AlgoQuest wargame terminal
This is the same SSH login the challenge page shows, opened from the browser.
BANNER
echo

read -rp "login as: " user
if [[ ! "$user" =~ ^(arpanet|hacker)[0-9]+$ ]]; then
    echo "Unknown login. Use the name shown on the challenge page, e.g. arpanet0." >&2
    exit 1
fi

exec ssh -p 2220 \
    -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR \
    -o ConnectTimeout=10 -o ServerAliveInterval=30 \
    "$user@localhost"
