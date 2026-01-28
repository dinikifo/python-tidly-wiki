"""
TiddlyWiki SQLite storage with FTS5 full-text search.
"""

import sqlite3
import json
from pathlib import Path
from typing import Optional


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS tiddlers (
  title       TEXT PRIMARY KEY,
  text        TEXT NOT NULL DEFAULT '',
  created     TEXT,
  modified    TEXT,
  tags_json   TEXT NOT NULL DEFAULT '[]',
  fields_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS tiddler_tags (
  title TEXT NOT NULL,
  tag   TEXT NOT NULL,
  PRIMARY KEY(title, tag),
  FOREIGN KEY(title) REFERENCES tiddlers(title) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_tiddler_tags_tag ON tiddler_tags(tag);

CREATE VIRTUAL TABLE IF NOT EXISTS tiddlers_fts
USING fts5(title, text, content='tiddlers', content_rowid='rowid');

CREATE TRIGGER IF NOT EXISTS tiddlers_ai AFTER INSERT ON tiddlers BEGIN
  INSERT INTO tiddlers_fts(rowid, title, text) VALUES (new.rowid, new.title, new.text);
END;

CREATE TRIGGER IF NOT EXISTS tiddlers_ad AFTER DELETE ON tiddlers BEGIN
  INSERT INTO tiddlers_fts(tiddlers_fts, rowid, title, text) VALUES ('delete', old.rowid, old.title, old.text);
END;

CREATE TRIGGER IF NOT EXISTS tiddlers_au AFTER UPDATE ON tiddlers BEGIN
  INSERT INTO tiddlers_fts(tiddlers_fts, rowid, title, text) VALUES ('delete', old.rowid, old.title, old.text);
  INSERT INTO tiddlers_fts(rowid, title, text) VALUES (new.rowid, new.title, new.text);
END;
"""


class TiddlerDB:
    def __init__(self, db_path: str = "tiddlers.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self):
        """Initialize database schema."""
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self):
        self.conn.close()

    # --- Import ---

    def import_json(self, json_path: str) -> int:
        """Import tiddlers from TiddlyWiki JSON export. Returns count imported."""
        with open(json_path, "r", encoding="utf-8") as f:
            tiddlers = json.load(f)

        count = 0
        for t in tiddlers:
            title = t.get("title")
            if not title:
                continue

            text = t.get("text", "")
            created = t.get("created")
            modified = t.get("modified")

            # Tags can be string (space-separated with [[brackets]]) or list
            tags_raw = t.get("tags", [])
            if isinstance(tags_raw, str):
                tags = self._parse_tags_string(tags_raw)
            else:
                tags = tags_raw

            # All other fields go into fields_json
            known_keys = {"title", "text", "created", "modified", "tags"}
            fields = {k: v for k, v in t.items() if k not in known_keys}

            self._upsert_tiddler(title, text, created, modified, tags, fields)
            count += 1

        self.conn.commit()
        return count

    def _parse_tags_string(self, tags_str: str) -> list[str]:
        """Parse TW tag string: 'tag1 [[tag with spaces]] tag2'"""
        tags = []
        i = 0
        while i < len(tags_str):
            if tags_str[i : i + 2] == "[[":
                # Bracketed tag
                end = tags_str.find("]]", i + 2)
                if end != -1:
                    tags.append(tags_str[i + 2 : end])
                    i = end + 2
                else:
                    i += 2
            elif tags_str[i].isspace():
                i += 1
            else:
                # Unbracketed tag
                end = i
                while end < len(tags_str) and not tags_str[end].isspace():
                    end += 1
                tags.append(tags_str[i:end])
                i = end
        return tags

    def _upsert_tiddler(
        self,
        title: str,
        text: str,
        created: Optional[str],
        modified: Optional[str],
        tags: list[str],
        fields: dict,
    ):
        """Insert or replace a tiddler."""
        self.conn.execute(
            """
            INSERT OR REPLACE INTO tiddlers (title, text, created, modified, tags_json, fields_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (title, text, created, modified, json.dumps(tags), json.dumps(fields)),
        )

        # Update normalized tags
        self.conn.execute("DELETE FROM tiddler_tags WHERE title = ?", (title,))
        for tag in tags:
            self.conn.execute(
                "INSERT OR IGNORE INTO tiddler_tags (title, tag) VALUES (?, ?)",
                (title, tag),
            )

    # --- Query ---

    def get_tiddler(self, title: str) -> Optional[dict]:
        """Get a single tiddler by title."""
        row = self.conn.execute(
            "SELECT * FROM tiddlers WHERE title = ?", (title,)
        ).fetchone()
        if row:
            return self._row_to_dict(row)
        return None

    def _row_to_dict(self, row: sqlite3.Row) -> dict:
        """Convert a database row to a tiddler dict."""
        return {
            "title": row["title"],
            "text": row["text"],
            "created": row["created"],
            "modified": row["modified"],
            "tags": json.loads(row["tags_json"]),
            "fields": json.loads(row["fields_json"]),
        }

    def search_title(self, query: str, limit: int = 100) -> list[str]:
        """Search tiddlers by title (LIKE match)."""
        rows = self.conn.execute(
            "SELECT title FROM tiddlers WHERE title LIKE ? ORDER BY title LIMIT ?",
            (f"%{query}%", limit),
        ).fetchall()
        return [r["title"] for r in rows]

    def search_text(self, query: str, limit: int = 100) -> list[str]:
        """Full-text search over title + text using FTS5."""
        # Escape special FTS5 characters and add prefix matching
        escaped = query.replace('"', '""')
        fts_query = f'"{escaped}"*'
        rows = self.conn.execute(
            """
            SELECT title FROM tiddlers_fts
            WHERE tiddlers_fts MATCH ?
            ORDER BY rank
            LIMIT ?
            """,
            (fts_query, limit),
        ).fetchall()
        return [r["title"] for r in rows]

    def search_tag(self, tag: str, limit: int = 100) -> list[str]:
        """Find all tiddlers with a specific tag."""
        rows = self.conn.execute(
            """
            SELECT title FROM tiddler_tags
            WHERE tag = ?
            ORDER BY title
            LIMIT ?
            """,
            (tag, limit),
        ).fetchall()
        return [r["title"] for r in rows]

    def all_tags(self) -> list[str]:
        """Get all unique tags."""
        rows = self.conn.execute(
            "SELECT DISTINCT tag FROM tiddler_tags ORDER BY tag"
        ).fetchall()
        return [r["tag"] for r in rows]

    def all_titles(self, limit: int = 1000) -> list[str]:
        """Get all tiddler titles."""
        rows = self.conn.execute(
            "SELECT title FROM tiddlers ORDER BY title LIMIT ?", (limit,)
        ).fetchall()
        return [r["title"] for r in rows]

    def count(self) -> int:
        """Total number of tiddlers."""
        return self.conn.execute("SELECT COUNT(*) FROM tiddlers").fetchone()[0]

    # --- Write operations ---

    def save_tiddler(
        self,
        title: str,
        text: str,
        tags: list[str],
        fields: Optional[dict] = None,
        created: Optional[str] = None,
    ) -> None:
        """Save a new or existing tiddler."""
        from datetime import datetime

        # Generate TW-style timestamp: YYYYMMDDHHmmssmmm
        now = datetime.now().strftime("%Y%m%d%H%M%S") + "000"

        # Get existing tiddler to preserve created date
        existing = self.get_tiddler(title)
        if existing and not created:
            created = existing.get("created") or now
        elif not created:
            created = now

        fields = fields or {}

        self._upsert_tiddler(title, text, created, now, tags, fields)
        self.conn.commit()

    def delete_tiddler(self, title: str) -> bool:
        """Delete a tiddler. Returns True if deleted."""
        cursor = self.conn.execute(
            "DELETE FROM tiddlers WHERE title = ?", (title,)
        )
        self.conn.commit()
        return cursor.rowcount > 0

    def rename_tiddler(self, old_title: str, new_title: str) -> bool:
        """Rename a tiddler. Returns True if successful."""
        if old_title == new_title:
            return True

        # Check if new title already exists
        if self.get_tiddler(new_title):
            return False

        existing = self.get_tiddler(old_title)
        if not existing:
            return False

        # Create new, delete old
        self.save_tiddler(
            new_title,
            existing["text"],
            existing["tags"],
            existing["fields"],
            existing["created"],
        )
        self.delete_tiddler(old_title)
        return True

    def export_json(self, json_path: str) -> int:
        """Export all tiddlers to TiddlyWiki JSON format. Returns count exported."""
        rows = self.conn.execute(
            "SELECT title, text, created, modified, tags_json, fields_json FROM tiddlers ORDER BY title"
        ).fetchall()

        tiddlers = []
        for row in rows:
            tiddler = {
                "title": row[0],
                "text": row[1],
            }
            if row[2]:
                tiddler["created"] = row[2]
            if row[3]:
                tiddler["modified"] = row[3]

            # Convert tags list back to TW string format
            tags = json.loads(row[4])
            if tags:
                tag_parts = []
                for tag in tags:
                    if " " in tag:
                        tag_parts.append(f"[[{tag}]]")
                    else:
                        tag_parts.append(tag)
                tiddler["tags"] = " ".join(tag_parts)

            # Merge extra fields
            fields = json.loads(row[5])
            tiddler.update(fields)

            tiddlers.append(tiddler)

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(tiddlers, f, indent=2, ensure_ascii=False)

        return len(tiddlers)
