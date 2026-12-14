# Sourced by init.sh. Sets state_path to the state volume, which Quix mounts at Quix__Deployment__State__Path.
state_path=${Quix__Deployment__State__Path:-/app/state}
if [ ! -d "$state_path" ]; then
  echo "state: $state_path is not mounted - enable State on this deployment" >&2
  exit 1
fi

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
