from types import SimpleNamespace

from healthsense_ai import consumer


class FakeClient:
    def __init__(self):
        self.calls = []

    def ack(self, mid, qos):
        self.calls.append(("ack", mid, qos))
        return 0


def test_ack_is_sent_only_after_payload_processing(monkeypatch):
    client = FakeClient()

    def fake_process(payload, topic):
        client.calls.append(("commit", payload, topic))
        return {"status": "processed", "event_id": "hs-1619-ack-01", "ack_safe": True}

    monkeypatch.setattr(consumer, "process_payload", fake_process)
    message = SimpleNamespace(
        payload=b'{"event_id":"hs-1619-ack-01"}',
        topic="healthsense/1619/telemetry",
        qos=1,
        mid=42,
    )

    consumer.handle_message(client, message)

    assert client.calls[0][0] == "commit"
    assert client.calls[1] == ("ack", 42, 1)


def test_consumer_client_uses_manual_ack_and_persistent_session():
    client = consumer.build_client()
    assert client._manual_ack is True
    assert client._clean_session is False
