"""Mention contract tests: mock all outgoing HTTP; never connect to WhatsApp."""
import asyncio
import unittest
from unittest.mock import Mock, patch

import main
import whatsapp


class MentionTests(unittest.TestCase):
    def test_mcp_to_bridge_payload_preserves_personal_jids(self):
        mentions = ["15550000001", "100000000000001@lid"]
        text = "Hello @15550000001 and @100000000000001"
        response = Mock(status_code=200)
        response.json.return_value = {"success": True, "message": "sent"}
        with patch.object(whatsapp.requests, "post", return_value=response) as post:
            result = main.send_message("test-group@g.us", text, mentions=mentions)
        self.assertEqual(result, {"success": True, "message": "sent"})
        post.assert_called_once_with(
            whatsapp.WHATSAPP_API_BASE_URL + "/send",
            json={"recipient": "test-group@g.us", "message": text, "mentions": mentions},
        )

    def test_existing_calls_omit_optional_payload_field(self):
        response = Mock(status_code=200)
        response.json.return_value = {"success": True, "message": "sent"}
        for kwargs in [{}, {"mentions": None}, {"mentions": []}]:
            with self.subTest(kwargs=kwargs), patch.object(whatsapp.requests, "post", return_value=response) as post:
                self.assertTrue(main.send_message("test-group@g.us", "plain", **kwargs)["success"])
                self.assertEqual(post.call_args.kwargs["json"], {"recipient": "test-group@g.us", "message": "plain"})

    def test_empty_recipient_does_not_send(self):
        with patch.object(whatsapp.requests, "post") as post:
            self.assertFalse(main.send_message("", "test", mentions=["15550000001"])["success"])
            post.assert_not_called()

    def test_bridge_failure_is_not_reported_as_success(self):
        response = Mock(status_code=500, text="bridge unavailable")
        with patch.object(whatsapp.requests, "post", return_value=response):
            self.assertFalse(main.send_message("test-group@g.us", "test", mentions=["15550000001"])["success"])

    def test_mcp_schema_exposes_optional_string_list(self):
        tools = asyncio.run(main.mcp.list_tools())
        schema = next(tool.inputSchema for tool in tools if tool.name == "send_message")
        self.assertNotIn("mentions", schema.get("required", []))
        mention_schema = schema["properties"]["mentions"]
        variants = mention_schema.get("anyOf", [mention_schema])
        self.assertTrue(any(v.get("type") == "array" and v.get("items", {}).get("type") == "string" for v in variants))


if __name__ == "__main__":
    unittest.main()
