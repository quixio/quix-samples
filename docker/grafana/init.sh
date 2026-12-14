#!/bin/sh
set -e

. /state.sh
STATE_DIR="$state_path/grafana"
RUN_USER=grafana
export GF_PATHS_DATA="$STATE_DIR/data" \
       GF_PATHS_LOGS="$STATE_DIR/logs" \
       GF_PATHS_PLUGINS="$STATE_DIR/plugins" \
       GF_DASHBOARDS_PATH="$STATE_DIR/dashboards"

state_exec /run.sh grafana-server --homepath=/usr/share/grafana
