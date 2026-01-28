# TiddlyWiki Viewer

A lightweight Python desktop application for viewing, searching, and editing TiddlyWiki JSON exports.

## Features

- **SQLite storage** with FTS5 full-text search
- **Three search modes**: Title, Text (full-text), Tag
- **Create, edit, and delete tiddlers**
- **Internal link navigation**: Click `[[links]]` to jump between tiddlers
- **Back/forward history**: Navigate through viewed tiddlers
- **TiddlyWiki markup rendering**: headings, lists, tables, code blocks, bold, italic, links
- **Import/Export**: Round-trip JSON for TiddlyWiki compatibility
- **Clean, responsive UI** with PySide6

## Requirements

- Python 3.10+
- PySide6
- PySide6-WebEngine (for the preview pane)

## Installation

```bash
pip install PySide6 PySide6-WebEngine
```

## Usage

```bash
python main.py
```

### First Time Setup

1. **File → New Database** - Create a new SQLite database
2. **File → Import JSON** - Import your TiddlyWiki JSON export
3. Search and browse!

### Exporting from TiddlyWiki

In TiddlyWiki, go to **Tools → Export All → JSON File** to get the JSON export.

### Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| Ctrl+O | Open database |
| Ctrl+I | Import JSON |
| Ctrl+Shift+E | Export JSON |
| Ctrl+Shift+N | New database |
| Ctrl+Shift+A | Show all tiddlers |
| Ctrl+Shift+T | Show all tags |
| Ctrl+N | New tiddler |
| Ctrl+E | Edit current tiddler |
| Ctrl+Shift+D | Delete current tiddler |
| Alt+Left | Go back |
| Alt+Right | Go forward |
| Ctrl+Q | Quit |

**Tips:**
- Double-click a tiddler in the list to edit it
- Click `[[links]]` in the preview to navigate between tiddlers
- Use back/forward buttons or Alt+Left/Right to navigate history

## Supported Markup

### Blocks

- **Headings**: `!` through `!!!!!!`
- **Unordered lists**: `* item`, `** nested`
- **Ordered lists**: `# item`, `## nested`
- **Mixed lists**: `*#` combinations
- **Fenced code**: ` ``` ` blocks
- **TW code**: `{{{ }}}` blocks
- **Horizontal rule**: `----`
- **Tables**: `|a|b|`, `|!header|`, `|caption|c`, `|class|k`

### Inline

- **Bold**: `''text''`
- **Italic**: `//text//`
- **Inline code**: `` `code` ``
- **Links**: `[[Title]]`, `[[Caption|Title]]`

## Architecture

```
tiddly/
├── db.py          # SQLite storage, FTS5 search, JSON import
├── renderer.py    # TiddlyWiki markup → HTML converter
├── main.py        # PySide6 GUI application
└── sample_tiddlers.json  # Sample data for testing
```

## What's NOT Supported

- Macros, transclusion, widgets, filters
- Plugin system
- Full TiddlyWiki fidelity (by design)
- rowspan/colspan in tables (markers are ignored)

## AI-assistance disclosure

This project was created by a human author with significant assistance from
an AI coding assistant (OpenAI’s ChatGPT / GPT-5.1 Thinking).

The AI was used for:

- Brainstorming the architecture and feature set.
- Iterating on the interpreter logic and JSON runtime design.
- Helping refine the GUI bridge and example scripts.
- Producing and polishing documentation like this README.

All code and decisions were reviewed and accepted by a human before being committed.

---

## License

This software is released under [The Unlicense](https://unlicense.org/).

It is dedicated to the public domain. You can copy, modify, publish, use,
compile, sell, or distribute it for any purpose, commercial or
non-commercial, and by any means.

