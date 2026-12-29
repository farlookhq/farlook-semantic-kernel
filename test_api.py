import json
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

CASES = json.loads(Path(__file__).with_name("cases.json").read_text())


def check(test, call, case):
    method, path = call.args
    test.assertEqual(
        (method, path), (case["method"], "https://farlook.dev" + case["path"])
    )
    test.assertEqual(call.kwargs["headers"]["Authorization"], "Bearer test")
    test.assertEqual(
        call.kwargs["headers"].get("Idempotency-Key"),
        case["args"].get("idempotency_key"),
    )
    test.assertEqual(
        call.kwargs.get("params" if method == "GET" else "json") or {}, case["params"]
    )
    test.assertFalse(call.kwargs.get("json" if method == "GET" else "params"))


import farlook_semantic_kernel_api as api


class ApiTests(unittest.IsolatedAsyncioTestCase):
    @patch.dict(
        "os.environ",
        FARLOOK_API_KEY="test",
        FARLOOK_ALLOW_WRITES="1",
        FARLOOK_WEBHOOK_URL="https://example.org/notify",
        FARLOOK_WEBHOOK_SECRET="s" * 32,
        FARLOOK_ALERT_EMAIL="",
        FARLOOK_SLACK_URL="",
    )
    @patch("httpx.request")
    async def test_all_routes(self, send):
        from semantic_kernel import Kernel

        kernel = Kernel()
        kernel.add_plugin(api.FarlookAPI(), plugin_name="FarlookAPI")
        self.assertEqual(len(CASES), 27)
        for k, case in CASES.items():
            with self.subTest(operation=k):
                args = case["args"]
                send.return_value = httpx.Response(
                    200,
                    request=httpx.Request("GET", "https://farlook.dev"),
                    json={"marker": k},
                )
                fn = {"search": "search_full", "extract": "extract_full"}.get(k, k)
                result = (
                    await kernel.invoke(
                        plugin_name="FarlookAPI", function_name=fn, **args
                    )
                ).value
                self.assertEqual(result, {"marker": k})
                check(self, send.call_args, case)
        self.assertEqual(send.call_count, 27)

    @patch.dict("os.environ", FARLOOK_API_KEY="test")
    @patch("httpx.request")
    def test_redaction(self, send):
        send.return_value = httpx.Response(
            403,
            text="private detail",
            request=httpx.Request("GET", "https://farlook.dev"),
        )
        with self.assertRaisesRegex(RuntimeError, "403") as result:
            api._invoke("usage", {})
        self.assertNotIn("private", str(result.exception))

    def test_guards(self):
        for key in api.WRITES:
            args = CASES[key]["args"]
            with self.assertRaises(ValueError):
                api.build_request(key, args, {})
            with self.assertRaises(ValueError):
                api.build_request(
                    key, dict(args, confirm=False), {"allow_writes": True}
                )
        url = "https://example.org/"
        for key, args in [
            ("batch_extract", {"urls": [url, url]}),
            ("job", {"job_id": "../usage"}),
            ("data_method", {"platform": "../usage", "method": "item"}),
            ("data_call", {"platform": "store", "method": "item", "params_json": "[]"}),
            ("create_monitor", {"url": url, "interval_seconds": 60, "confirm": True}),
            ("get_monitor", {"monitor_id": "wrong"}),
            ("logs", {"cursor": "0"}),
            ("contents", {"ids": [url] * 11, "snapshot_as_of": "2026-01-01"}),
            ("map", {"url": "https://staff:pass@example.org/"}),
            ("research", {"query": "docs", "mode": "other"}),
            (
                "rewind",
                {
                    "url": url,
                    "format": "diff",
                    "snapshot_as_of": "2025-01-03",
                    "compare_as_of": "2025-01-01",
                },
            ),
            (
                "rewind",
                {"url": url, "format": "markdown", "snapshot_as_of": "2025-02-29"},
            ),
            (
                "extract",
                {"url": url, "options_json": '{"url":"https://other.example"}'},
            ),
            ("crawl", {"url": url, "max_pages": 21}),
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                api.build_request(key, args, {"allow_writes": True})

    def test_analysis_options(self):
        args = {
            "url": "https://example.org/",
            "snapshot_as_of": "2026-01-01",
            "format": "markdown_html",
        }
        analysis = {
            "summary": {"query": "cost"},
            "highlights": {"maxCharacters": 12, "semantic": False},
        }
        request = api.build_request(
            "rewind", dict(args, options_json=json.dumps(analysis)), {}
        )[2]
        self.assertEqual(request["formats"], ["markdown", "html"])
        self.assertEqual(request["highlights"], analysis["highlights"])
        for obj in [
            {"summary": {"unknown": 1}},
            {"highlights": {"maxCharacters": 0}},
            {"summary": {"query": "a" * 301}},
        ]:
            with self.assertRaises(ValueError):
                api.build_request(
                    "rewind", dict(args, options_json=json.dumps(obj)), {}
                )

    def test_capture_modes(self):
        for fmt in ("timeline", "markdown", "html"):
            args = {"url": "https://example.org/", "format": fmt}
            if fmt != "timeline":
                args["snapshot_as_of"] = "2026-01-01T12:00:00.000Z"
            self.assertEqual(api.build_request("rewind", args, {})[2]["formats"], [fmt])
