"""Offline tests for optional downloads and editorial review."""

import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from datetime import date, timedelta
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import editorial
import update

DECK = (update.ROOT / "facts.tsv").read_bytes()
NEXT = b"test-101\tExample\tLiteral $(echo test) and %s.\tNo interpolation.\thttps://example.org/doc\n"


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="release test ")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        env = patch.dict(os.environ, FUNFACT_HOME=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.source = self.home / "download.tsv"
        self.source.write_bytes(DECK + NEXT)
        self.folder = self.home / ".first-comment-data"
        self.cache = self.folder / "facts.tsv"

    def test_invalid_download_keeps_working_copy(self):
        update.main(["update", str(self.source)])
        for raw in (b"", DECK, DECK + NEXT[:-1], DECK + NEXT * 2,
                    DECK + NEXT.replace(b"Literal", b"\x1b[31m"),
                    DECK + NEXT.replace(b"Literal", b"x" * 78),
                    DECK + NEXT.replace(b"https:", b"http:"),
                    DECK + NEXT.replace(b"test-101", b"other"),
                    DECK + NEXT + NEXT.replace(b"test-101", b"other"),
                    DECK + NEXT + b"x" * update.LIMIT + b"\n"):
            self.source.write_bytes(raw)
            with self.assertRaises(ValueError):
                update.main(["update", str(self.source)])
            self.assertEqual(self.cache.read_bytes(), DECK + NEXT)
        self.assertFalse((self.folder / "busy").exists())

    def test_interrupted_write(self):
        with patch.object(os, "replace", side_effect=OSError("Disk full")):
            with self.assertRaises(OSError):
                update.main(["update", str(self.source)])
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_schedule_and_retry(self):
        update.main(["updates", "auto", str(self.source)])
        self.assertEqual(self.cache.read_bytes(), DECK + NEXT)
        due = self.folder / "due"
        with patch.object(update, "fetch") as download:
            update.main(["scheduled"])
            download.assert_not_called()
        due.write_text("2001-01-01")
        self.source.unlink()
        with self.assertRaises(ValueError):
            update.main(["scheduled"])
        self.assertEqual(due.read_text().strip(), str(date.today() + timedelta(days=1)))
        self.assertEqual(self.cache.read_bytes(), DECK + NEXT)
        update.main(["updates", "manual"])
        with patch.object(update, "fetch") as download:
            update.main(["scheduled"])
            download.assert_not_called()

    def test_missing_or_untrusted_source(self):
        for source in ("http://example.org/data", "file:///tmp/data", "https://user:pass@example.org/",
                       "https://", "relative/path", "https://bad host/"):
            with self.assertRaises(ValueError):
                update.fetch(source)
        with self.assertRaises(ValueError):
            update.NoRedirect().redirect_request()
        with patch.object(update, "ROOT", self.home):
            with self.assertRaisesRegex(ValueError, "No public GitHub origin"):
                update.main(["update"])

    def test_github_clone(self):
        (self.home / ".git").mkdir()
        for origin in ("https://github.com/a/b.git", "git@github.com:a/b.git"):
            with patch.object(update, "ROOT", self.home), patch.object(update.subprocess, "run",
                    side_effect=[Mock(stdout=origin), Mock(stdout="origin/trunk")]):
                self.assertEqual(update.github_source(),
                                 "https://raw.githubusercontent.com/a/b/trunk/facts.tsv")

    def test_same_size_correction(self):
        corrected = DECK.replace(b"One missing comma", b"One omitted comma", 1)
        self.assertNotEqual(corrected, DECK)
        self.assertEqual(len(corrected), len(DECK))
        self.source.write_bytes(corrected)
        update.main(["update", str(self.source)])
        self.assertEqual(self.cache.read_bytes(), corrected)

    def test_editorial_rejects_unverified_or_malformed_suggestions(self):
        values = NEXT.decode().strip().split("\t")
        good = dict(zip(editorial.FIELDS, values))
        items = [good, good, dict(good, id="other", greeting="Unseen", source="https://example.org/no"),
                 dict(good, id="text", greeting="A\nB"), dict(good, id="upper", greeting="x" * 90)]
        response = {"status": "completed", "output": [
            {"type": "web_search_call", "action": {"sources": [{"url": good["source"]}]}},
            {"type": "message", "content": [
                {"type": "output_text", "text": json.dumps({"entries": items})}]}]}
        self.assertEqual(editorial.proposals(DECK, response), NEXT)
        # Exercise the real request and append paths against a stub response.
        path = self.home / "facts.tsv"
        path.write_bytes(DECK)
        with patch.object(editorial, "__file__", str(self.home / "editorial.py")), \
                patch.dict(os.environ, OPENAI_MODEL="example", OPENAI_API_KEY="fake"), \
                patch.object(sys, "argv", ["editorial.py", "--write"]), \
                patch.object(editorial, "build_opener") as opener:
            opener.return_value.open.return_value = io.BytesIO(json.dumps(response).encode())
            editorial.main()
            request = opener.return_value.open.call_args.args[0]
            self.assertEqual(json.loads(request.data)["tools"], [{"type": "web_search"}])
        self.assertEqual(path.read_bytes(), DECK + NEXT)
        response["output"].pop(0)
        self.assertFalse(editorial.proposals(DECK, response))
        with self.assertRaises(ValueError):
            editorial.proposals(DECK, {"status": "incomplete"})


if __name__ == "__main__":
    unittest.main()
