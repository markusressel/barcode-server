#!/bin/sh

set -eu

# Keep the supplementary groups of the container (docker run --group-add), but not the group 0 of root
groups=""
for gid in $(id -G); do
  if [ "$gid" != 0 ]; then
    groups="${groups:+${groups},}${gid}"
  fi
done

# setpriv takes numeric IDs that need no entry in /etc/passwd or /etc/group, unlike sudo
if [ -n "$groups" ]; then
  exec setpriv --reuid="${PUID}" --regid="${PGID}" --groups="${groups}" "$@"
else
  exec setpriv --reuid="${PUID}" --regid="${PGID}" --clear-groups "$@"
fi
