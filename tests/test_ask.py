"""Test the conversation loop with a fake Ollama server. No real model is used."""

import contextlib
import io
import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

import ask
import search_notes


def tool_call(name, arguments):
    return {
        "role": "assistant",
        "content": "",
        "tool_calls": [{"function": {"name": name, "arguments": arguments}}],
    }


class AskTest(unittest.TestCase):
    def setUp(self):
        self.replies = []  # what the fake model says, in order
        self.chats = []  # what our program sent to the fake model
        test = self

        class FakeOllama(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send({"models": [{"name": "plain"}, {"name": "tooly"}]})

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path == "/api/show":
                    tools = ["tools"] if body["model"] == "tooly" else []
                    self.send({"capabilities": ["completion", *tools]})
                else:
                    test.chats.append(body)
                    self.send({"message": test.replies.pop(0)})

            def send(self, data):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(data).encode())

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), FakeOllama)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.host = f"http://127.0.0.1:{server.server_port}"

        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.log_file = Path(temporary.name) / "calls.log"
        patcher = mock.patch.object(
            ask, "log_call", lambda *args: search_notes.log_call(*args, log_file=self.log_file)
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_ask(self, *arguments):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ask.main(["--host", self.host, *arguments])
        return code, out.getvalue(), err.getvalue()

    def test_tool_result_goes_back_to_the_model(self):
        self.replies = [
            tool_call("search_notes", {"keyword": "snapshot"}),
            {"role": "assistant", "content": "A commit is a snapshot (git.md)."},
        ]
        code, out, _ = self.run_ask("What is a commit?")
        self.assertEqual(code, 0)
        self.assertIn("A commit is a snapshot (git.md).", out)
        self.assertIn("results=1", out)
        self.assertIn('"keyword": "snapshot"', self.log_file.read_text(encoding="utf-8"))

        self.assertEqual(self.chats[0]["model"], "tooly")
        last = self.chats[1]["messages"][-1]
        self.assertEqual((last["role"], last["tool_name"]), ("tool", "search_notes"))
        self.assertIn("git.md", last["content"])

    def test_log_shows_when_the_singular_was_used(self):
        self.replies = [
            tool_call("search_notes", {"keyword": "commits"}),
            {"role": "assistant", "content": "Found it."},
        ]
        self.assertEqual(self.run_ask("What do my notes say about commits?")[0], 0)
        self.assertIn(
            '{"keyword": "commits"} results=1 searched_for="commit"',
            self.log_file.read_text(encoding="utf-8"),
        )

    def test_no_tool_call_means_no_log(self):
        self.replies = [{"role": "assistant", "content": "Hello!"}]
        self.assertEqual(self.run_ask("Hi")[0], 0)
        self.assertFalse(self.log_file.exists())

    def test_bad_requests_are_refused_and_logged(self):
        self.replies = [
            tool_call("delete_notes", {}),
            tool_call("search_notes", {}),
            {"role": "assistant", "content": "Sorry."},
        ]
        self.assertEqual(self.run_ask("Delete my notes")[0], 0)
        log = self.log_file.read_text(encoding="utf-8")
        self.assertIn("error=unknown_tool", log)
        self.assertIn("error=invalid_keyword", log)

    def test_endless_tool_calls_are_stopped(self):
        self.replies = [tool_call("search_notes", {"keyword": "git"})] * 20
        code, _, err = self.run_ask("Loop")
        self.assertEqual(code, 1)
        self.assertIn("no answer after", err)
        self.assertEqual(len(self.chats), ask.MAX_TOOL_ROUNDS)

    def test_check_lists_tool_support(self):
        code, out, _ = self.run_ask("--check")
        self.assertEqual(code, 0)
        self.assertIn("plain: cannot call tools", out)
        self.assertIn("tooly: can call tools", out)

    def test_missing_ollama_gives_a_clear_error(self):
        self.host = "http://127.0.0.1:1"
        code, _, err = self.run_ask("Hi")
        self.assertEqual(code, 1)
        self.assertIn("Is it running?", err)


if __name__ == "__main__":
    unittest.main()
