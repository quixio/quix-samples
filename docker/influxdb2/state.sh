# Sourced by init.sh. With State on (Quix__Deployment__State__Path set, or /app/state mounted) sets state_path to the
# state volume and exits if it is not writable after 3 tries 5 s apart; with State off, to the container disk.
# Warns when the volume is SMB storage and logs what state_path holds.
if [ -n "$Quix__Deployment__State__Path" ] || [ -d /app/state ]; then
  state_path=${Quix__Deployment__State__Path:-/app/state}
  try=1
  until touch "$state_path/.state-probe"; do
    if [ "$try" -eq 3 ]; then
      echo "state: State is on but $state_path is not mounted or not writable after 3 tries - not starting on the container disk" >&2
      exit 1
    fi
    echo "state: $state_path is not usable, try $try of 3" >&2
    try=$((try + 1))
    sleep 5
  done
  rm -f "$state_path/.state-probe"
else
  echo "state: State is off - data stays on the container disk and is lost on restart" >&2
  state_path=/var/lib/quix-state
  mkdir -p "$state_path"
fi
case $(stat -f -c %t "$state_path") in
  fe534d42 | ff534d42) echo "state: $state_path is SMB storage, which does not keep file ownership - a database that needs it will fail to start" >&2 ;;
esac
echo "state: $state_path holds $(du -sh "$state_path" | cut -f1): $(ls -d "$state_path"/* "$state_path"/*/* 2>/dev/null | tr '\n' ' ')"

# Runs "$@" as RUN_USER, which owns the data directory STATE_DIR.
state_exec() {
  mkdir -p "$STATE_DIR"
  run_group=$(id -g "$RUN_USER")
  if chown "$RUN_USER:$run_group" "$STATE_DIR"; then
    find "$STATE_DIR" ! -user "$RUN_USER" -exec chown -h "$RUN_USER:$run_group" {} +
    run_as=$RUN_USER
  else
    run_as=$(stat -c %u:%g "$STATE_DIR")
    case $run_as in 0:*) run_as=$RUN_USER ;; esac
  fi
  echo "state: $STATE_DIR owned by $(stat -c %u:%g "$STATE_DIR"), starting as $run_as"
  exec gosu "$run_as" "$@"
}
