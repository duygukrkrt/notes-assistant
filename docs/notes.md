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

TODO: my model, my question, the answer, and the line from `logs/tool_calls.log`.

## What did not work

TODO

## What I learned

TODO, in my own words. Questions that may help:

- Who runs the tool, the model or my program?
- Why does the model get the tool's description and not its code?
- When did the model decide not to use the tool?

## What I think

TODO, in my own words.
