#!/usr/bin/env python3
"""Hermetic tests for the NetDoctor GUI's request and ping helpers."""
import importlib.util
import io
import os
import unittest
from types import SimpleNamespace
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("netdoctor_gui", os.path.join(ROOT, "netdoctor-gui.py"))
gui = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gui)


class RequestLengthTests(unittest.TestCase):
    def test_accepts_missing_zero_and_bounded_lengths(self):
        self.assertEqual(gui.request_length(None), 0)
        self.assertEqual(gui.request_length("0"), 0)
        self.assertEqual(gui.request_length(" 42 "), 42)
        self.assertEqual(gui.request_length(str(gui.MAX_REQUEST_BYTES)), gui.MAX_REQUEST_BYTES)

    def test_rejects_invalid_and_oversized_lengths(self):
        for value in ("", "-1", "+1", "1.5", "many", str(gui.MAX_REQUEST_BYTES + 1)):
            with self.subTest(value=value):
                self.assertIsNone(gui.request_length(value))

    def test_json_reader_rejects_bad_and_oversized_bodies(self):
        handler = gui.H.__new__(gui.H)
        handler.headers = {"Content-Length": "1"}
        handler.rfile = io.BytesIO(b"{")
        self.assertEqual(handler._read_json(), (None, 400))

        handler.headers = {"Content-Length": str(gui.MAX_REQUEST_BYTES + 1)}
        handler.rfile = io.BytesIO()
        self.assertEqual(handler._read_json(), (None, 413))


class PingTests(unittest.TestCase):
    @mock.patch.object(gui.subprocess, "run")
    @mock.patch.object(gui.sys, "platform", "darwin")
    def test_macos_ping_uses_millisecond_response_timeout(self, run):
        run.return_value = SimpleNamespace(stdout="64 bytes from example.com: time<1 ms\n")
        self.assertEqual(gui.ping_once("example.com"), 1.0)
        args, kwargs = run.call_args
        self.assertEqual(args[0], ["ping", "-c", "1", "-W", "2000", "example.com"])
        self.assertEqual(kwargs["timeout"], 4)

    @mock.patch.object(gui.subprocess, "run")
    @mock.patch.object(gui.sys, "platform", "linux")
    def test_other_platform_keeps_seconds_timeout(self, run):
        run.return_value = SimpleNamespace(stdout="64 bytes from example.com: time=12.5 ms\n")
        self.assertEqual(gui.ping_once("example.com"), 12.5)
        self.assertEqual(run.call_args.args[0], ["ping", "-c", "1", "-W", "2", "example.com"])

    @mock.patch.object(gui.subprocess, "run", side_effect=FileNotFoundError)
    def test_ping_failure_returns_none(self, _run):
        self.assertIsNone(gui.ping_once("example.com"))


if __name__ == "__main__":
    unittest.main()
