#!/bin/sh
set -e

. /state.sh
STATE_DIR="$state_path/redis"
RUN_USER=redis

state_exec redis-server /usr/local/etc/redis/redis.conf --dir "$STATE_DIR"
