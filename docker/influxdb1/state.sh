# Sourced by init.sh. Sets state_path to the state volume, which Quix mounts at Quix__Deployment__State__Path,
# or to the container disk when that volume is missing or does not keep file permissions (e.g. SMB) on 3 tries,
# and logs what it holds.
state_path=${Quix__Deployment__State__Path:-/app/state}
state_probe=$state_path/.state-probe
state_try=1
until { touch "$state_probe" && chmod 600 "$state_probe" && [ "$(stat -c %a "$state_probe")" = 600 ]; } 2>/dev/null; do
  if [ "$state_try" = 3 ]; then
    echo "state: $state_path is not mounted or does not keep file permissions - data stays on the container disk and is lost on restart" >&2
    state_path=/var/lib/quix-state
    mkdir -p "$state_path"
    break
  fi
  echo "state: $state_path is not usable, try $state_try of 3" >&2
  state_try=$((state_try + 1))
  sleep 5
done
rm -f "$state_probe"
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
