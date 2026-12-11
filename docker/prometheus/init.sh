#!/bin/sh
set -e

. /state.sh
STATE_DIR="$state_path/prom"
RUN_USER=nobody

state_exec /bin/prometheus --config.file=/etc/prometheus/prometheus.yml --storage.tsdb.path="$STATE_DIR" --storage.tsdb.retention.size=1GB
