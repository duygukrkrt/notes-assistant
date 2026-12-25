"""The one tool the assistant has: a read-only keyword search in notes/."""

import json
import os
from datetime import datetime
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
NOTES_DIR = PROJECT_DIR / "notes"
LOG_FILE = PROJECT_DIR / "logs" / "tool_calls.log"

NOTE_SUFFIXES = {".md", ".txt"}
MAX_MATCHES = 30  # keeps the reply small enough for a local model
MAX_LINE_LENGTH = 300


def search_notes(keyword, notes_dir=NOTES_DIR):
    """Find the lines in the notes that contain keyword, ignoring case.

    If nothing matches an English plural such as "commits", "commit" is tried too.
    Returns {"searched_for": the word that was used, "total": number of matching
    lines, "matches": the first MAX_MATCHES}.
    Raises ValueError if keyword is not usable text.
    """
    if not isinstance(keyword, str) or not keyword.strip():
        raise ValueError("keyword must be non-empty text")

    keyword = keyword.strip()
    root = Path(notes_dir).resolve()
    result = _find(keyword, root)
    for singular in _possible_singulars(keyword):
        if result["total"]:
            break
        shorter = _find(singular, root)
        if shorter["total"]:
            result = shorter
    return result


def _find(keyword, root):
    """Search every note once for exactly this keyword."""
    wanted = _fold(keyword)
    total = 0
    matches = []

    for path in _note_files(root):
        with path.open("r", encoding="utf-8-sig", errors="replace") as file:
            for line_number, line in enumerate(file, start=1):
                if wanted not in _fold(line):
                    continue
                total += 1
                if len(matches) < MAX_MATCHES:
                    matches.append(
                        {
                            "file": path.relative_to(root).as_posix(),
                            "line": line_number,
                            "text": line.strip()[:MAX_LINE_LENGTH],
                        }
                    )

    return {"searched_for": keyword, "total": total, "matches": matches}


def _possible_singulars(word):
    """Return shorter forms to try: commits -> commit, branches -> branche, branch."""
    lower = word.lower()
    if not lower.endswith("s") or lower.endswith("ss"):
        return []
    forms = [word[:-1]]
    if lower.endswith("es"):
        forms.append(word[:-2])
    # Very short leftovers would match inside unrelated words.
    return [form for form in forms if len(form) >= 3]


def log_call(tool, arguments, outcome, log_file=LOG_FILE):
    """Write one tool call to the screen and to the log file."""
    time = datetime.now().astimezone().isoformat(timespec="seconds")
    # json.dumps escapes line breaks, so one call is always exactly one line.
    details = json.dumps(arguments, ensure_ascii=False)
    entry = f"{time} tool={json.dumps(tool)} arguments={details} {outcome}"

    print(f"[tool] {entry}")
    log_file = Path(log_file)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with log_file.open("a", encoding="utf-8") as file:
        file.write(entry + "\n")


def _note_files(root):
    """Yield the note files that are really inside root, in a stable order."""
    for folder, subfolders, names in os.walk(root, followlinks=False):
        subfolders.sort()
        for name in sorted(names):
            path = Path(folder) / name
            if path.suffix.lower() not in NOTE_SUFFIXES:
                continue
            # resolve() follows links, so a link to a file outside is refused here.
            real_path = path.resolve()
            if real_path.is_relative_to(root) and real_path.is_file():
                yield path


def _fold(text):
    """Lower-case text, treating the Turkish letters I, ı, İ and i as the same."""
    return text.replace("İ", "i").replace("ı", "i").casefold()
