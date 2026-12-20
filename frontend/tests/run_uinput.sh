#!/bin/sh
# Runs the uinput end-to-end test as root. Exit 77 (ctest SKIP) when /dev/uinput or passwordless sudo is unavailable.
BIN="$1"
# The test closes a virtual SW_LID switch. On a systemd host logind treats that as a real lid close and
# may suspend the machine (a CI runner VM then stalls until the job timeout), so hold a lid inhibitor.
INH=""
# Only when logind is reachable (not in containers/chroots without a system bus). If it is reachable and
# then refuses the lock, systemd-inhibit fails and so does the test: never bypass the inhibition silently.
if command -v systemd-inhibit >/dev/null 2>&1 && systemd-inhibit --list >/dev/null 2>&1; then
  INH="systemd-inhibit --what=handle-lid-switch:sleep:shutdown --who=rotate-uinput-e2e --why=virtual-lid-test --mode=block"
fi
if [ -w /dev/uinput ] && [ "$(id -u)" = 0 ]; then exec $INH timeout -s KILL -k 5 60 "$BIN"; fi
if sudo -n true 2>/dev/null && [ -e /dev/uinput ]; then
  # timeout runs on the root side: ctest cannot signal a root child, so the bound must live inside sudo
  exec sudo -n env TMPDIR="${TMPDIR:-/tmp}" $INH timeout -s KILL -k 5 60 "$BIN"; fi
echo "SKIP: no root access to /dev/uinput" >&2
exit 77
