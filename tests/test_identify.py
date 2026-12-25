import asyncio
import base64
import hashlib
import os
import sys
import unittest

import msgpack

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import simpleobsws


class FakeWebSocket:
    def __init__(self):
        self.sent = []

    async def send(self, data):
        self.sent.append(data)


def sent_identify(client, password=""):
    ws = FakeWebSocket()
    client.ws = ws
    asyncio.run(client._send_identify(password, client.identification_parameters))
    return msgpack.unpackb(ws.sent[0])


class IdentifyTests(unittest.TestCase):
    def make_client(self, parameters=None):
        client = simpleobsws.WebSocketClient(
            identification_parameters=parameters or simpleobsws.IdentificationParameters()
        )
        client.hello_message = {"obsWebSocketVersion": "5.5.2", "rpcVersion": 1}
        return client

    def test_identify_has_no_removed_ignore_nonfatal_field(self):
        payload = sent_identify(self.make_client())
        self.assertEqual(payload, {"op": 1, "d": {"rpcVersion": 1}})
        self.assertNotIn("ignoreNonFatalRequestChecks", payload["d"])

    def test_event_subscriptions_are_sent(self):
        payload = sent_identify(self.make_client(simpleobsws.IdentificationParameters(eventSubscriptions=33)))
        self.assertEqual(payload["d"]["eventSubscriptions"], 33)

    def test_removed_field_is_rejected_by_constructor(self):
        with self.assertRaises(TypeError):
            simpleobsws.IdentificationParameters(ignoreNonFatalRequestChecks=False)

    def test_authentication_string_is_computed(self):
        client = self.make_client()
        client.password = "supersecret"
        client.hello_message["authentication"] = {"challenge": "challenge123", "salt": "salt456"}
        payload = sent_identify(client, password=client.password)
        secret = base64.b64encode(hashlib.sha256(b"supersecretsalt456").digest())
        expected = base64.b64encode(hashlib.sha256(secret + b"challenge123").digest()).decode()
        self.assertEqual(payload["d"]["authentication"], expected)

    def test_no_identify_before_hello(self):
        client = simpleobsws.WebSocketClient()
        client.hello_message = None
        ws = FakeWebSocket()
        client.ws = ws
        asyncio.run(client._send_identify("", client.identification_parameters))
        self.assertEqual(ws.sent, [])


if __name__ == "__main__":
    unittest.main()
