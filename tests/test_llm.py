"""Tests for the Bedrock and Gemini provider order."""

from __future__ import annotations

import io
import json
import unittest
import urllib.error
from unittest.mock import MagicMock, patch

import core.llm as llm


class Refused(Exception):
    """Looks like a botocore ClientError."""

    def __init__(self, code: str, message: str = ""):
        super().__init__(message or code)
        self.response = {"Error": {"Code": code}}


def _bedrock_reply(text: str) -> MagicMock:
    client = MagicMock()
    client.converse.return_value = {"output": {"message": {"content": [{"text": text}]}}}
    return client


def _gemini_reply(text: str) -> MagicMock:
    response = MagicMock()
    response.__enter__.return_value.read.return_value = json.dumps(
        {"candidates": [{"content": {"parts": [{"text": text}]}}]}
    ).encode()
    return response


def _http_error(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("https://example.test", code, "error", {}, io.BytesIO())


class TestProviders(unittest.TestCase):
    def setUp(self):
        for target, value in {
            "BEDROCK_MODEL_ID": "test-model", "GEMINI_API_KEY": "test-key", "_bedrock": None, "_bedrock_retry_at": 0.0,
        }.items():
            patcher = patch.object(llm, target, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        sleep = patch("core.llm.time.sleep")
        sleep.start()
        self.addCleanup(sleep.stop)

    def test_bedrock_is_used_first(self):
        llm._bedrock = _bedrock_reply("from bedrock")
        with patch("urllib.request.urlopen") as gemini:
            self.assertEqual(llm.call_llm("hi", "be brief"), "from bedrock")
        gemini.assert_not_called()
        self.assertEqual(llm._bedrock.converse.call_args.kwargs["system"], [{"text": "be brief"}])

    def test_json_is_extracted_from_extra_text(self):
        llm._bedrock = _bedrock_reply('Here you go:\n```json\n{"a": {"b": 1}}\n```')
        self.assertEqual(json.loads(llm.call_llm("hi", response_format="json")), {"a": {"b": 1}})

    def test_refused_access_uses_gemini_and_pauses_bedrock(self):
        llm._bedrock = MagicMock()
        llm._bedrock.converse.side_effect = Refused("ValidationException", "Operation not allowed")
        with patch("urllib.request.urlopen", return_value=_gemini_reply("from gemini")), self.assertLogs("arthsetu.llm"):
            self.assertEqual(llm.call_llm("one"), "from gemini")
            self.assertEqual(llm.call_llm("two"), "from gemini")
        self.assertEqual(llm._bedrock.converse.call_count, 1)

    def test_bedrock_is_tried_again_after_the_pause(self):
        llm._bedrock = _bedrock_reply("back")
        llm._bedrock_retry_at = llm.time.monotonic() - 1
        self.assertEqual(llm.call_llm("hi"), "back")

    def test_other_bedrock_errors_do_not_pause_it(self):
        llm._bedrock = MagicMock()
        for code in ("ThrottlingException", "ValidationException"):
            llm._bedrock.converse.reset_mock()
            llm._bedrock.converse.side_effect = Refused(code, "try later or shorten the input")
            with self.subTest(code=code), patch("urllib.request.urlopen", return_value=_gemini_reply("ok")), \
                 self.assertLogs("arthsetu.llm"):
                llm.call_llm("one")
                llm.call_llm("two")
                self.assertEqual(llm._bedrock.converse.call_count, 2)

    def test_gemini_is_retried_once_when_overloaded(self):
        llm.BEDROCK_MODEL_ID = ""
        with patch("urllib.request.urlopen", side_effect=[_http_error(503), _gemini_reply("ok")]) as gemini:
            self.assertEqual(llm.call_llm("hi"), "ok")
        self.assertEqual(gemini.call_count, 2)

    def test_returns_none_when_everything_fails(self):
        llm.BEDROCK_MODEL_ID = ""
        with patch("urllib.request.urlopen", side_effect=_http_error(400)) as gemini, self.assertLogs("arthsetu.llm"):
            self.assertIsNone(llm.call_llm("hi"))
        self.assertEqual(gemini.call_count, 1)

    def test_gemini_key_is_not_in_the_url(self):
        llm.BEDROCK_MODEL_ID = ""
        with patch("urllib.request.urlopen", return_value=_gemini_reply("ok")) as gemini:
            llm.call_llm("hi")
        self.assertNotIn("test-key", gemini.call_args.args[0].full_url)


if __name__ == "__main__":
    unittest.main()
