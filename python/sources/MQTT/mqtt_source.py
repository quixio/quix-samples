import functools
import json
import logging
import time
from threading import Event
from typing import Literal, Optional, Tuple, Union

import paho.mqtt.client as paho
from paho.mqtt.packettypes import PacketTypes
from paho.mqtt.properties import Properties
from quixstreams.logging import LOGGER_NAME
from quixstreams.sources import (
    ClientConnectFailureCallback,
    ClientConnectSuccessCallback,
    Source,
)

# A child of the "quixstreams" logger, so these lines share the app's log format
# and level.
logger = logging.getLogger(f"{LOGGER_NAME}.sources.mqtt")

ProtocolVersion = Literal["3.1", "3.1.1", "5"]
PROTOCOLS = {"3.1": paho.MQTTv31, "3.1.1": paho.MQTTv311, "5": paho.MQTTv5}

# Connection refusals worth waiting out. Any other refusal (bad credentials, not
# authorized, client id rejected...) will not fix itself, so the source fails
# loudly instead of retrying forever while looking healthy.
RETRYABLE_REFUSALS = {"Server unavailable", "Server busy", "Connection rate exceeded"}

# How often to remind the logs that the broker is still unreachable.
DISCONNECTED_LOG_INTERVAL = 30


def _guarded(callback):
    """
    Route an exception raised inside a paho callback into `_fail`.

    paho runs callbacks on its network thread. An exception escaping one kills
    that thread while the source keeps "running" with nothing left to read
    messages or reconnect.
    """

    @functools.wraps(callback)
    def wrapper(self, *args):
        try:
            callback(self, *args)
        except Exception as exc:
            self._fail(exc)

    return wrapper


class MQTTSource(Source):
    """
    Reads messages from an MQTT broker and produces them to Kafka, staying
    subscribed across connection drops.

    The message value is the raw MQTT payload. When the payload is a JSON object,
    its `_key` and `_timestamp` (milliseconds) fields set the Kafka key and
    timestamp; otherwise the key is the MQTT topic and the timestamp is the time
    the message is produced.

    Connection handling:

    - The connection is retried with exponential back-off for as long as the
      source runs, and the topic is re-subscribed on every reconnect.
    - A refusal that cannot fix itself (bad credentials, subscription denied)
      stops the source with an error instead of retrying.
    - With `persistent_session=True` the broker keeps the subscription and queues
      QoS 1 messages while the source is away, so a drop does not leave a gap.
    """

    def __init__(
        self,
        topic: str,
        client_id: str,
        server: str,
        port: int,
        username: Optional[str] = None,
        password: Optional[str] = None,
        version: ProtocolVersion = "3.1.1",
        tls_enabled: bool = True,
        qos: Literal[0, 1] = 1,
        persistent_session: bool = False,
        session_expiry: int = 3600,
        keepalive: int = 30,
        connect_timeout: float = 20,
        reconnect_max_delay: int = 30,
        on_client_connect_success: Optional[ClientConnectSuccessCallback] = None,
        on_client_connect_failure: Optional[ClientConnectFailureCallback] = None,
    ):
        """
        :param topic: MQTT topic to subscribe to; wildcards allowed, e.g. `sensors/#`.
        :param client_id: MQTT client identifier. Must be stable across restarts
            for `persistent_session` to have any effect.
        :param server: MQTT broker host, without a protocol prefix.
        :param port: MQTT broker port.
        :param username: Username for broker authentication.
        :param password: Password for broker authentication.
        :param version: MQTT protocol version: "3.1", "3.1.1" or "5".
        :param tls_enabled: Whether to connect over TLS.
        :param qos: Subscription Quality of Service, 0 or 1.
        :param persistent_session: Ask the broker to keep the session while the
            source is disconnected, and to deliver the QoS 1 messages it missed
            once it is back.
        :param session_expiry: Seconds the broker keeps a persistent session after
            a disconnect. MQTT 5 only; older versions leave expiry to the broker.
        :param keepalive: Seconds between pings. A silently dead connection is
            noticed after roughly 1.5 times this.
        :param connect_timeout: Seconds to keep retrying the first connection
            before giving up.
        :param reconnect_max_delay: Upper bound, in seconds, of the back-off
            between reconnection attempts.
        :param on_client_connect_success: Called once the broker accepted the
            first connection.
        :param on_client_connect_failure: Called with the exception when the first
            connection fails.
        """
        super().__init__(
            name=client_id,
            on_client_connect_success=on_client_connect_success,
            on_client_connect_failure=on_client_connect_failure,
        )
        if version not in PROTOCOLS:
            raise ValueError(
                f"Invalid MQTT version {version!r}; valid: {', '.join(PROTOCOLS)}"
            )
        if qos not in (0, 1):
            raise ValueError(f"Unsupported MQTT QoS level {qos!r}; valid: 0, 1")
        if persistent_session and not client_id:
            raise ValueError("A client_id is required for a persistent session")

        self._topic = topic
        self._client_id = client_id
        self._server = server
        self._port = port
        self._username = username
        self._password = password
        self._version = version
        self._tls_enabled = tls_enabled
        self._qos = qos
        self._persistent_session = persistent_session
        self._session_expiry = session_expiry
        self._keepalive = keepalive
        self._connect_timeout = connect_timeout
        self._reconnect_max_delay = reconnect_max_delay

        # The source is pickled into a subprocess before it starts, so anything
        # that cannot be pickled is created in setup().
        self._client: Optional[paho.Client] = None
        self._connected: Optional[Event] = None
        self._error: Optional[Exception] = None

    @property
    def _address(self) -> str:
        return f"{self._server}:{self._port}"

    def setup(self):
        """
        Connect and wait until the broker has accepted the connection.

        Raises if the broker cannot be reached within `connect_timeout`, or
        refuses the connection for a reason that retrying will not fix.
        """
        self._connected = Event()
        self._client = self._create_client()
        try:
            self._connect()
        except Exception as exc:
            self._error = exc
            self._close()
            raise

    def run(self):
        # A failed setup() is final, even if the failure callback swallowed it.
        if self._error:
            raise self._error

        # paho's network thread delivers the messages and reconnects by itself;
        # this loop only watches for shutdown and reports long outages.
        down_since = last_report = None
        try:
            while self.running:
                now = time.monotonic()
                if self._client.is_connected():
                    down_since = None
                elif down_since is None:
                    down_since = last_report = now
                elif now - last_report >= DISCONNECTED_LOG_INTERVAL:
                    last_report = now
                    logger.warning(
                        "Still disconnected from MQTT broker at %s after %ds; retrying",
                        self._address,
                        now - down_since,
                    )
                time.sleep(0.5)
        finally:
            self._close()

        # Errors are recorded on paho's thread; raising here, on the source's own
        # thread, is what actually stops the Application.
        if self._error:
            raise self._error

    def _create_client(self) -> paho.Client:
        client = paho.Client(
            callback_api_version=paho.CallbackAPIVersion.VERSION2,
            client_id=self._client_id,
            protocol=PROTOCOLS[self._version],
            # MQTT 5 sets this per connection instead, see _connect_options().
            clean_session=None if self._version == "5" else not self._persistent_session,
        )
        if self._username:
            client.username_pw_set(self._username, self._password)
        if self._tls_enabled:
            client.tls_set()
        client.reconnect_delay_set(min_delay=1, max_delay=self._reconnect_max_delay)
        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_subscribe = self._on_subscribe
        client.on_message = self._on_message
        return client

    def _connect_options(self) -> dict:
        if self._version != "5":
            return {}
        if not self._persistent_session:
            return {"clean_start": True}
        properties = Properties(PacketTypes.CONNECT)
        properties.SessionExpiryInterval = self._session_expiry
        return {"clean_start": False, "properties": properties}

    def _connect(self):
        deadline = time.monotonic() + self._connect_timeout
        delay = 1
        while True:
            try:
                self._client.connect(
                    self._server,
                    self._port,
                    keepalive=self._keepalive,
                    **self._connect_options(),
                )
                break
            except OSError as exc:
                if not self.running:
                    return
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise ConnectionError(
                        f"Could not reach MQTT broker at {self._address}: {exc}"
                    ) from exc
                logger.warning(
                    "MQTT broker at %s is not reachable (%s); retrying",
                    self._address,
                    exc,
                )
                time.sleep(min(delay, remaining))
                delay = min(delay * 2, 5)

        # The TCP connection is up; the broker still has to accept the client.
        # From here on paho's network thread owns the connection.
        self._client.loop_start()
        while not self._connected.wait(0.2):
            if self._error:
                raise self._error
            if not self.running:
                return
            if time.monotonic() >= deadline:
                raise ConnectionError(
                    f"MQTT broker at {self._address} did not accept the connection "
                    f"within {self._connect_timeout:.0f}s"
                )

    def _close(self):
        client, self._client = self._client, None
        if client is not None:
            client.disconnect()
            client.loop_stop()

    def _fail(self, error: Exception):
        """Record a fatal error and stop the source; `run` re-raises it."""
        if self._error is None:
            self._error = error
        self.stop()

    @_guarded
    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            if reason_code.getName() not in RETRYABLE_REFUSALS:
                raise ConnectionError(
                    f"MQTT broker at {self._address} refused the connection: "
                    f"{reason_code}"
                )
            logger.warning(
                "MQTT broker at %s refused the connection (%s); retrying",
                self._address,
                reason_code,
            )
            return

        logger.info(
            "Connected to MQTT broker at %s%s",
            self._address,
            " (session resumed)" if flags.session_present else "",
        )
        # Subscribe on every connection, not once at startup: unless it resumed a
        # persistent session, the broker has forgotten the subscription, and a
        # reconnected client would otherwise sit there receiving nothing.
        result, _ = client.subscribe(self._topic, qos=self._qos)
        if result != paho.MQTT_ERR_SUCCESS:
            # The connection dropped again already; the next one re-subscribes.
            logger.warning(
                "Could not subscribe to '%s': %s",
                self._topic,
                paho.error_string(result),
            )
        self._connected.set()

    @_guarded
    def _on_disconnect(self, client, userdata, flags, reason_code, properties):
        # paho can report the same drop twice; only the first one is news.
        was_connected = self._connected.is_set()
        self._connected.clear()
        if was_connected and self.running:
            logger.warning(
                "Lost connection to MQTT broker at %s (%s); reconnecting",
                self._address,
                reason_code,
            )

    @_guarded
    def _on_subscribe(self, client, userdata, mid, reason_codes, properties):
        refused = [str(code) for code in reason_codes if code.is_failure]
        if refused:
            raise ConnectionError(
                f"MQTT broker rejected the subscription to '{self._topic}': "
                f"{', '.join(refused)}"
            )
        logger.info("Subscribed to '%s'", self._topic)

    @_guarded
    def _on_message(self, client, userdata, msg: paho.MQTTMessage):
        if not self.running:
            return
        key, timestamp = _key_and_timestamp(msg)
        self.produce(key=key, value=msg.payload, timestamp=timestamp)


def _key_and_timestamp(msg: paho.MQTTMessage) -> Tuple[Union[str, bytes], Optional[int]]:
    """
    Take the Kafka key and timestamp from the `_key` and `_timestamp` fields of a
    JSON object payload.

    Anything else, including payloads that are not JSON at all, is keyed by MQTT
    topic and timestamped by Kafka when produced.
    """
    key, timestamp = msg.topic, None
    try:
        payload = json.loads(msg.payload)
    except ValueError:
        return key, timestamp
    if not isinstance(payload, dict):
        return key, timestamp

    if payload.get("_key") is not None:
        key = payload["_key"]
        if not isinstance(key, (str, bytes)):
            key = str(key)
    try:
        timestamp = int(payload["_timestamp"])
    except (KeyError, TypeError, ValueError):
        pass
    return key, timestamp
