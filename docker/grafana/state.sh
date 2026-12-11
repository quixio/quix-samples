# Sourced by init.sh with STATE_DIR (and RUN_USER for state_exec) set; requires the state volume.
# Quix mounts it at Quix__Deployment__State__Path; /app/state is linked to it when the path differs.
state_path=${Quix__Deployment__State__Path:-/app/state}
if [ ! -d "$state_path" ]; then
  echo "state: $state_path is not mounted - enable State on this deployment" >&2
  exit 1
fi
[ -e /app/state ] || { mkdir -p /app; ln -s "$state_path" /app/state; }
case $STATE_DIR in
  "$state_path"|"$state_path"/*|/app/state|/app/state/*) ;;
  *)
    echo "state: $STATE_DIR is not on the state volume $state_path - data there is lost on restart" >&2
    exit 1
    ;;
esac
mkdir -p "$STATE_DIR"

state_exec() {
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
