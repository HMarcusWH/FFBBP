#!/bin/sh
# Join the caller's already admitted cgroup before starting the fixed worker.
# This ordering helper does not establish cgroup delegation or host qualification.
set -eu
if [ "$#" -lt 2 ]; then
    printf '%s\n' 'cgroup path and worker command required' >&2
    exit 2
fi
leaf=$1
shift
if [ ! -d "$leaf" ] || [ ! -f "$leaf/cgroup.procs" ]; then
    printf '%s\n' 'cgroup process entry is unavailable' >&2
    exit 2
fi
printf '%s\n' "$$" > "$leaf/cgroup.procs"
exec "$@"
