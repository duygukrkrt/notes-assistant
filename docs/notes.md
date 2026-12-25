# Project notes (draft)

Source of the idea: [microsoft/ai-agents-for-beginners, lesson 4: Tool Use Design
Pattern](https://github.com/microsoft/ai-agents-for-beginners/tree/main/04-tool-use),
MIT License.

## What I did

- Connected a local Ollama model to one real tool, `search_notes(keyword)`.
- Kept the tool read-only and inside `notes/`.
- Logged every tool call to the screen and to `logs/tool_calls.log`.
- Used plain Python instead of an agent framework.

## How the lesson maps to this code

| Idea in the lesson | Where it is here |
| --- | --- |
| Tool schema | `TOOLS` in `ask.py` |
| Function execution logic | `run_tool` in `ask.py` |
| Message handling | `answer` in `ask.py` |
| Error handling and validation | `run_tool` and `search_notes` |
| State management | the `messages` list in `ask.py` |

## Proof of a real run

Run on 2026-12-25 on Windows with the model `qwen3:latest`.

Lines from `logs/tool_calls.log`. The first line is from before the plural fix and
the last line is from after it:

```
2026-12-25T05:44:48+03:00 tool="search_notes" arguments={"keyword": "commits"} results=0
2026-12-25T05:46:27+03:00 tool="search_notes" arguments={"keyword": "commit"} results=1
2026-12-25T05:49:30+03:00 tool="search_notes" arguments={"keyword": "commits"} results=1 searched_for="commit"
```

- Question, before and after the fix: "What do my notes say about commits?"
- Answer before: the notes do not contain any information about commits.
- Answer after: line 4 of `git.md`, "A commit saves a snapshot of the project with a
  message."
- The middle line is from "Search my notes for the word commit".
- For "What is 2 + 2?" the model answered 4 without calling the tool.
- `python -m unittest` on the same computer: 20 tests, OK (skipped=2).

## What did not work

TODO

## What I learned

TODO, in my own words. Questions that may help:

- Who runs the tool, the model or my program?
- Why does the model get the tool's description and not its code?
- When did the model decide not to use the tool?

## What I think

TODO, in my own words.
