import os
import unittest
from unittest.mock import patch

import farlook_semantic_kernel as api

URL = "https://example.org/"


class TestTools(unittest.IsolatedAsyncioTestCase):
    @patch.dict(os.environ, FARLOOK_API_KEY="test")
    @patch.object(api, "Farlook")
    async def test_framework(self, sdk):
        client = sdk.return_value
        client.search.return_value = {
            "results": [{"title": "Title", "url": URL, "content": "Intro"}]
        }
        client.extract.return_value = {
            "data": [{"url": URL, "content": {"markdown": "# Title"}}]
        }
        from semantic_kernel import Kernel

        kernel = Kernel()
        kernel.add_plugin(api.FarlookPlugin(), plugin_name="Farlook")
        result = await kernel.invoke(
            plugin_name="Farlook", function_name="search", query="topic"
        )
        self.assertEqual(str(result), "Title: " + URL)
        result = await kernel.invoke(
            plugin_name="Farlook", function_name="extract", url=URL
        )
        self.assertEqual(str(result), "# Title")
        client.search.assert_any_call("topic", max_results=3)
        client.extract.assert_any_call(URL, formats=["markdown"])

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            api._search("  ")
        with self.assertRaises(ValueError):
            api._extract("file:///etc/hosts")

    @patch.dict(os.environ, clear=True)
    def test_missing_key(self):
        with self.assertRaises(KeyError):
            api._web()

    @patch.dict(os.environ, FARLOOK_API_KEY="test")
    @patch.object(api, "Farlook")
    async def test_history(self, sdk):
        args = {"url": URL, "start": "2026-01-01", "end": "2026-01-03"}
        diff = {"url": URL, "from": "earlier", "to": "later", "diff": "+ new"}
        client = sdk.return_value
        client.rewind.side_effect = [
            {"timeline": ["capture"]},
            {**diff, "request_id": "id"},
        ]
        from semantic_kernel import Kernel

        kernel = Kernel()
        kernel.add_plugin(api.FarlookArchive(), plugin_name="History")
        result = await kernel.invoke(
            plugin_name="History", function_name="timeline", url=URL
        )
        self.assertEqual(result.value, ["capture"])
        result = await kernel.invoke(
            plugin_name="History", function_name="compare", **args
        )
        self.assertEqual(result.value, diff)
        client.rewind.assert_any_call(URL, formats=["timeline"])
        client.rewind.assert_any_call(
            URL,
            snapshot_as_of=args["start"],
            compare_as_of=args["end"],
            formats=["diff"],
        )
        client.extract.assert_not_called()

    def test_reject_invalid_bounds(self):
        for limit in (-1, 11, 1.5, True):
            with self.assertRaises(ValueError):
                api._search("topic", limit)
        for cutoff in ("2025-02-29", "2026-01-01", "20270101"):
            with self.assertRaises(ValueError):
                api._compare(URL, "2026-01-01", cutoff)
        with self.assertRaises(ValueError):
            api._extract("https://user:password@example.org/")

    @patch.dict(os.environ, FARLOOK_API_KEY="test")
    @patch.object(api, "Farlook")
    def test_limits(self, sdk):
        sdk.return_value.search.return_value = {"results": []}
        self.assertEqual(api._search("topic", 7), [])
        sdk.return_value.search.assert_called_once_with("topic", max_results=7)
