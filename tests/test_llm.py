"""Tests for the Bedrock client. No other LLM provider may be used."""

from __future__ import annotations

import json
import pathlib
import unittest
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


class TestBedrock(unittest.TestCase):
    def setUp(self):
        for target, value in {"BEDROCK_MODEL_ID": "test-model", "_bedrock": None, "_bedrock_retry_at": 0.0}.items():
            patcher = patch.object(llm, target, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_bedrock_is_called_with_the_system_prompt(self):
        llm._bedrock = _bedrock_reply("from bedrock")
        self.assertEqual(llm.call_llm("hi", "be brief"), "from bedrock")
        self.assertEqual(llm._bedrock.converse.call_args.kwargs["system"], [{"text": "be brief"}])

    def test_json_is_extracted_from_extra_text(self):
        llm._bedrock = _bedrock_reply('Here you go:\n```json\n{"a": {"b": 1}}\n```')
        self.assertEqual(json.loads(llm.call_llm("hi", response_format="json")), {"a": {"b": 1}})

    def test_refused_access_returns_none_and_pauses_bedrock(self):
        llm._bedrock = MagicMock()
        llm._bedrock.converse.side_effect = Refused("ValidationException", "Operation not allowed")
        with self.assertLogs("arthsetu.llm"):
            self.assertIsNone(llm.call_llm("one"))
            self.assertIsNone(llm.call_llm("two"))
        self.assertEqual(llm._bedrock.converse.call_count, 1)

    def test_bedrock_is_tried_again_after_the_pause(self):
        llm._bedrock = _bedrock_reply("back")
        llm._bedrock_retry_at = llm.time.monotonic() - 1
        self.assertEqual(llm.call_llm("hi"), "back")

    def test_other_bedrock_errors_do_not_pause_it(self):
        for code in ("ThrottlingException", "ValidationException"):
            llm._bedrock = MagicMock()
            llm._bedrock.converse.side_effect = Refused(code, "try later or shorten the input")
            with self.subTest(code=code), self.assertLogs("arthsetu.llm"):
                llm.call_llm("one")
                llm.call_llm("two")
                self.assertEqual(llm._bedrock.converse.call_count, 2)

    def test_no_model_means_no_call(self):
        llm.BEDROCK_MODEL_ID = ""
        llm._bedrock = MagicMock()
        self.assertFalse(llm.llm_available())
        self.assertIsNone(llm.call_llm("hi"))
        llm._bedrock.converse.assert_not_called()

    def test_code_names_no_other_provider(self):
        root = pathlib.Path(llm.__file__).resolve().parent.parent
        files = [path for folder in ("agents", "core", "tools", "channels") for path in (root / folder).rglob("*.py")]
        files += [root / "main.py", root / "config.py", root / "requirements.txt"]
        for path in files:
            text = path.read_text(encoding="utf-8").lower()
            for name in ("gemini", "generativeai", "generativelanguage", "groq"):
                self.assertNotIn(name, text, str(path))


if __name__ == "__main__":
    unittest.main()
