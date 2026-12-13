#!/usr/bin/env bash
# Run only from a new, offline, ordinary-user container.
set -euo pipefail
if [[ "${1:-}" != --isolated ]]; then
    exec env -i PATH=/usr/bin:/bin LANG=C.UTF-8 TZ=UTC TERM=xterm \
        GROUP="${GROUP:?Set GROUP to a, b or c}" SOURCE="${SOURCE:-/source}" OUT="${OUT:-/out}" \
        bash /opt/ci18/run.sh --isolated
fi
umask 077
here=/opt/ci18
test "$(id -u)" != 0
case "$GROUP" in a|b|c) ;; *) echo "Invalid group" >&2; exit 2 ;; esac
SOURCE=$(realpath -e "$SOURCE")
OUT=$(realpath -e "$OUT")
[[ "$OUT" =~ ^/[a-zA-Z0-9._/-]+$ && -d "$SOURCE/tests" && -w "$OUT" && -d "$OUT" ]]
[[ "$OUT/" != "$SOURCE/"* && -z "$(ls -A "$OUT")" ]]
export OUT SOURCE
bx=$(mktemp -d)
cd "$bx"
export HOME=$bx
job= reader=
cleanup() {
    if [[ -n "$reader" ]]; then kill "$reader" 2>/dev/null || true; fi
    if [[ -n "$job" ]]; then kill "$job" 2>/dev/null || true; fi
    if [[ -f bochs.log ]]; then tail -100 bochs.log > "$OUT/shutdown.log"; fi
}
trap cleanup EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
echo "Building the selected x86 image for group $GROUP."
/opt/venv/bin/python -I -B "$here/pack.py" > "$OUT/build.json"
# The guest has a read-only boot CD and no host share or virtual network adapter.
dir=$here/run/usr
export LTDL_LIBRARY_PATH=$dir/lib/x86_64-linux-gnu/bochs/plugins
export BXSHARE=$dir/share/bochs
cat > bochsrc <<EOF
config_interface: textconfig
display_library: term, options="hideIPS"
memory: guest=928, host=928
romimage: file=$BXSHARE/BIOS-bochs-latest, options=fastboot
vgaromimage: file=$dir/share/vgabios/vgabios.bin
cpu: model=corei7_skylake_x, count=1, ips=80000000
pci: enabled=1, chipset=i440fx
mouse: enabled=0
boot: cdrom
ata0-master: type=cdrom, path="$bx/guest.iso", status=inserted
log: $bx/bochs.log
panic: action=fatal
error: action=report
info: action=report
debug: action=ignore
com1: enabled=1, mode=file, dev=$OUT/serial.log
EOF
cp bochsrc "$OUT/bochsrc"
echo c > boot.rc
# Debian Bochs uses a separate screen terminal for the debugger. Drain it
# continuously or the emulator eventually blocks on the terminal queue.
timeout -k 15s 18000s script -q -e -c \
    'exec /opt/ci18/run/usr/bin/bochs-bin -q -f bochsrc -rc boot.rc' \
    /dev/null </dev/null > "$OUT/console.log" 2>&1 &
job=$!
for i in {1..300}; do
    screen=$(sed -n 's/^Bochs connected to screen "\(\/dev\/pts\/[0-9][0-9]*\)".*/\1/p' "$OUT/console.log")
    if [[ "$screen" =~ ^/dev/pts/[0-9]+$ && -c "$screen" ]]; then break; fi
    kill -0 "$job" 2>/dev/null || break
    sleep 0.1
done
if [[ ! "$screen" =~ ^/dev/pts/[0-9]+$ || ! -c "$screen" ]]; then
    echo "Missing emulator screen" >&2
    exit 2
fi
stty raw -echo -ixon -ixoff < "$screen"
cat "$screen" > /dev/null 2>/dev/null &
reader=$!
while kill -0 "$job" 2>/dev/null; do
    stamp=$(date -u '+%FT%TZ')
    count=0
    phase=boot
    if [[ -f "$OUT/serial.log" ]]; then
        count=$(wc -c < "$OUT/serial.log")
        # panic=0 leaves a failed kernel halted for the full emulator timeout.
        # Only act on the terminal kernel marker before the guest starts pytest.
        if grep -q '^STATUS strict ' "$OUT/serial.log"; then
            phase=shutdown
        elif grep -q '^ARITHMETIC ' "$OUT/serial.log"; then
            phase=pytest
        elif grep -q '^START STRICT' "$OUT/serial.log"; then
            phase=imports
        elif grep -qE '^\[ *[0-9]+\.[0-9]+\] ---\[ end Kernel panic - not syncing:' "$OUT/serial.log"; then
            echo "Group $GROUP halted during kernel boot before pytest" >&2
            exit 2
        fi
    fi
    echo "$stamp group $GROUP phase $phase serial bytes $count" | tee -a "$OUT/progress.log"
    ps -C bochs-bin -o pid,stat,rss,pcpu,time,etime,wchan >> "$OUT/progress.log" || true
    sleep 30
done
rc=0
wait "$job" || rc=$?
job=
echo "$rc" > "$OUT/boot.exit"
echo "Group $GROUP Bochs exit $rc. Verifying shutdown and guest results."
kill "$reader" 2>/dev/null || true
wait "$reader" 2>/dev/null || true
reader=
tail -100 bochs.log > "$OUT/shutdown.log"
# The verifier independently checks the precise ACPI shutdown, the raw return
# codes and all test identities. It also retains valid nonpass receipts.
python3.13 -I -B "$here/verify.py" --group "$GROUP" "$OUT" --export
python3.13 -I -B "$here/verify.py" --group "$GROUP" "$OUT"
