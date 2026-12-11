from __future__ import annotations

import json
import queue
import time
from typing import Any

import paho.mqtt.client as mqtt


class MqttRoundTripClient:
    def __init__(self, config: dict[str, Any]):
        self.config = config
        protocol = mqtt.MQTTv31 if int(config.get("protocol", 3)) == 3 else mqtt.MQTTv311
        self.client = mqtt.Client(
            client_id=config["client_id"],
            clean_session=bool(config.get("clean_session", True)),
            protocol=protocol,
        )
        self.client.username_pw_set(config["username"], config["password"])
        self.client.reconnect_delay_set(
            min_delay=int(config.get("reconnect_delay", 4)),
            max_delay=max(int(config.get("reconnect_delay", 4)), 30),
        )
        self.messages: queue.Queue[dict[str, Any]] = queue.Queue()
        self.client.on_message = self._on_message

    def publish_and_wait(
        self,
        publish_topic: str,
        subscribe_topic: str,
        message: dict[str, Any],
        wait_seconds: int,
    ) -> dict[str, Any]:
        self.client.connect(self.config["broker"], int(self.config["port"]), int(self.config.get("keepalive", 60)))
        self.client.loop_start()
        all_messages: list[dict[str, Any]] = []
        matched_message: dict[str, Any] | None = None
        try:
            self.client.subscribe(subscribe_topic)
            time.sleep(0.3)
            payload = json.dumps(message, ensure_ascii=False)
            result = self.client.publish(publish_topic, payload=payload, qos=0)
            result.wait_for_publish(timeout=5)
            deadline = time.time() + wait_seconds
            while time.time() < deadline:
                try:
                    received = self.messages.get(timeout=0.5)
                except queue.Empty:
                    continue
                all_messages.append(received)
                if _same_device_data(received.get("payload"), message):
                    matched_message = received
                    break
            return {
                "matched": matched_message is not None,
                "matched_message": matched_message,
                "all_messages": all_messages,
                "all_message_count": len(all_messages),
            }
        finally:
            self.client.loop_stop()
            self.client.disconnect()

    def _on_message(self, _client, _userdata, msg) -> None:
        raw_payload = msg.payload.decode("utf-8", errors="replace")
        try:
            payload = json.loads(raw_payload)
        except json.JSONDecodeError:
            payload = raw_payload
        self.messages.put(
            {
                "topic": msg.topic,
                "payload": payload,
                "raw_payload": raw_payload,
                "qos": msg.qos,
                "retain": msg.retain,
            }
        )


def _same_device_data(received: Any, expected: dict[str, Any]) -> bool:
    if not isinstance(received, dict):
        return False
    return (
        received.get("device") == expected.get("device")
        and received.get("mac") == expected.get("mac")
        and received.get("data") == expected.get("data")
    )
