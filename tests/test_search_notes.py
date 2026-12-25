import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path

from search_notes import MAX_MATCHES, log_call, search_notes


class SearchNotesTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.notes = self.base / "notes"
        self.notes.mkdir()

    def write(self, name, text):
        path = self.notes / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def link(self, target, name):
        try:
            os.symlink(target, self.notes / name)
        except OSError:
            self.skipTest("this system does not allow symbolic links")

    def test_finds_lines_and_ignores_case(self):
        self.write("a.md", "first\nLearn GIT today\n")
        self.write("sub/b.txt", "git again\n")
        self.assertEqual(
            search_notes("git", self.notes),
            {
                "searched_for": "git",
                "total": 2,
                "matches": [
                    {"file": "a.md", "line": 2, "text": "Learn GIT today"},
                    {"file": "sub/b.txt", "line": 1, "text": "git again"},
                ],
            },
        )

    def test_turkish_letters_match_in_any_case(self):
        self.write("a.md", "İSTANBUL\nılık süt\n")
        self.assertEqual(search_notes("istanbul", self.notes)["total"], 1)
        self.assertEqual(search_notes("ILIK", self.notes)["total"], 1)

    def test_plural_falls_back_to_singular(self):
        self.write("a.md", "A commit saves a snapshot\nA branch is a line of work\n")
        for plural, singular in (("commits", "commit"), ("Branches", "Branch")):
            with self.subTest(plural=plural):
                result = search_notes(plural, self.notes)
                self.assertEqual((result["searched_for"], result["total"]), (singular, 1))

    def test_exact_match_is_preferred_over_singular(self):
        self.write("a.md", "one commit\ntwo commits\n")
        result = search_notes("commits", self.notes)
        self.assertEqual((result["searched_for"], result["total"]), ("commits", 1))

    def test_words_that_only_look_plural_are_not_shortened(self):
        self.write("a.md", "draw a proces\n")
        for keyword in ("aws", "process"):
            with self.subTest(keyword=keyword):
                self.assertEqual(search_notes(keyword, self.notes)["total"], 0)

    def test_other_file_types_are_ignored(self):
        self.write("a.py", "git")
        self.assertEqual(search_notes("git", self.notes)["total"], 0)

    def test_empty_or_wrong_keyword_is_refused(self):
        for keyword in ("", "  ", None, 5):
            with self.subTest(keyword=keyword), self.assertRaises(ValueError):
                search_notes(keyword, self.notes)

    def test_long_results_are_cut_but_counted(self):
        self.write("a.md", "git\n" * (MAX_MATCHES + 5))
        result = search_notes("git", self.notes)
        self.assertEqual(result["total"], MAX_MATCHES + 5)
        self.assertEqual(len(result["matches"]), MAX_MATCHES)

    def test_a_path_is_only_text_to_search_for(self):
        (self.base / "secret.txt").write_text("secret", encoding="utf-8")
        self.write("a.md", "nothing here")
        self.assertEqual(search_notes("../secret.txt", self.notes)["total"], 0)

    def test_file_link_to_outside_is_refused(self):
        (self.base / "secret.txt").write_text("secret", encoding="utf-8")
        self.link(self.base / "secret.txt", "link.txt")
        self.assertEqual(search_notes("secret", self.notes)["total"], 0)

    def test_folder_link_to_outside_is_refused(self):
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("secret", encoding="utf-8")
        self.link(outside, "linked")
        self.assertEqual(search_notes("secret", self.notes)["total"], 0)

    def test_search_changes_nothing(self):
        self.write("a.md", "git\n")
        path = self.notes / "a.md"
        before = (path.read_bytes(), path.stat().st_mtime_ns, os.listdir(self.notes))
        search_notes("git", self.notes)
        after = (path.read_bytes(), path.stat().st_mtime_ns, os.listdir(self.notes))
        self.assertEqual(before, after)

    def test_log_goes_to_screen_and_file_as_one_line(self):
        log_file = self.base / "logs" / "calls.log"
        screen = io.StringIO()
        with contextlib.redirect_stdout(screen):
            log_call("search_notes", {"keyword": "a\nb"}, "results=0", log_file)
        logged = log_file.read_text(encoding="utf-8")
        self.assertEqual(logged.count("\n"), 1)
        self.assertIn("results=0", logged)
        self.assertEqual(screen.getvalue(), "[tool] " + logged)


if __name__ == "__main__":
    unittest.main()
