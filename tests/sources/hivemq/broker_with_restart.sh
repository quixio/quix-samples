#!/bin/sh
# Runs the broker and publishes the test messages, restarting the broker in between:
# messages 0-2 go out before the restart, 3-5 after it. The source only delivers the
# second batch if it re-subscribes when it reconnects.
LOG=/tmp/mosquitto.log
SOURCE_CLIENT_ID=test-hivemq-source

start_broker() {
  mosquitto -c /mosquitto/config/mosquitto.conf >>"$LOG" 2>&1 &
  BROKER_PID=$!
}

# Block until the source has connected $1 times in total, going by the broker's
# "New client connected ... as <client id>" log lines.
wait_for_source() {
  until [ "$(grep -c "as $SOURCE_CLIENT_ID" "$LOG")" -ge "$1" ]; do
    sleep 1
  done
  sleep 2  # give it a moment to subscribe
}

publish() {
  for id in "$@"; do
    # --insecure: the certificate is issued to "mosquitto", not "localhost"
    mosquitto_pub -h localhost -p 8883 --cafile /mosquitto/certs/ca.crt --insecure \
      -u testuser -P testpass -q 1 -t test/topic \
      -m "{\"id\":$id,\"message\":\"test_message_$id\"}"
    echo "Published message $id"
  done
}

trap 'kill "$BROKER_PID" 2>/dev/null; exit 0' TERM INT

: >"$LOG"
tail -f "$LOG" &

start_broker
wait_for_source 1
publish 0 1 2

echo "Restarting the broker"
kill "$BROKER_PID"
wait "$BROKER_PID"
sleep 3
start_broker
wait_for_source 2
publish 3 4 5

wait "$BROKER_PID"
