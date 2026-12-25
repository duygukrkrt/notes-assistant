# notes-assistant

A small terminal assistant that calls a tool to search local notes.

You ask a question. A local model running in [Ollama](https://ollama.com) decides
whether it needs your notes. If it does, it calls `search_notes(keyword)`, reads
the matching lines and answers. It uses only the Python standard library.

## Setup

You need Python 3.9 or newer, Ollama, and a model that can call tools.

```
python ask.py --check
```

This lists your models and says which ones can call tools. If none can, get one,
for example with `ollama pull qwen3`. On some systems the command is `python3`.

## Use

```
python ask.py "What do my notes say about commits?"
python ask.py
python ask.py --model qwen3 "What is on my shopping list?"
```

Without a question it keeps asking until you type `exit`. Without `--model` it uses
the first installed model that can call tools.

Put your notes in `notes/` as `.md` or `.txt` files. The files there now are
examples. Notes in `notes/private/` are searched too, but Git ignores them.

## How it works

1. `ask.py` sends your question and a description of the tool to the model.
2. The model answers, or asks for `search_notes` with a keyword.
3. `ask.py` checks the request, runs the search and logs the call.
4. The result goes back to the model, which answers or searches again, for at
   most 5 rounds.

## Limits on the tool

- It only reads. There is no code in the tool that writes to `notes/`.
- It takes a keyword, not a path, so the model cannot choose which file to open.
- Links that lead outside `notes/` are skipped.
- Every call is shown on the screen and added to `logs/tool_calls.log`:

```
2026-12-23T09:10:48+00:00 tool="search_notes" arguments={"keyword": "tool"} results=2
```

The search matches exact text, not meaning. There is one exception: if an English
plural finds nothing, its singular is tried, so `commits` also finds `commit`. The
log then ends with `searched_for="commit"`. The model can still misread a note or
choose a poor keyword, so check answers that matter.

## Tests

```
python -m unittest
```

The tests use a fake Ollama server, so they do not show how well a real model
chooses keywords or answers.

## Credit

Inspired by [microsoft/ai-agents-for-beginners, lesson 4: Tool Use Design
Pattern](https://github.com/microsoft/ai-agents-for-beginners/tree/main/04-tool-use),
MIT License, Copyright (c) Microsoft Corporation. The idea comes from the lesson.
The code here was written for this project and none was copied.
