"""
TiddlyWiki Viewer - PySide6 Desktop Application

A simple viewer for TiddlyWiki JSON exports with full-text search.
"""

import sys
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QSplitter,
    QLineEdit,
    QComboBox,
    QListWidget,
    QListWidgetItem,
    QLabel,
    QFileDialog,
    QMenuBar,
    QStatusBar,
    QMessageBox,
    QDialog,
    QDialogButtonBox,
    QPlainTextEdit,
    QFormLayout,
    QToolBar,
    QToolButton,
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEnginePage
from PySide6.QtCore import Qt, QUrl, Slot
from PySide6.QtGui import QAction, QKeySequence
from urllib.parse import unquote

from db import TiddlerDB
from renderer import render_tiddler


class TiddlerPage(QWebEnginePage):
    """Custom page to intercept internal tw:// links."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.link_clicked_callback = None

    def acceptNavigationRequest(self, url: QUrl, nav_type, is_main_frame: bool) -> bool:
        if url.scheme() == "tw":
            # URL format: tw://tiddler/Encoded%20Title
            path = url.path()
            if path.startswith("/"):
                path = path[1:]
            # URL decode the title
            title = unquote(path)
            if title and self.link_clicked_callback:
                self.link_clicked_callback(title)
            return False  # Don't navigate, we handle it
        return super().acceptNavigationRequest(url, nav_type, is_main_frame)


class TiddlerEditor(QDialog):
    """Dialog for creating/editing tiddlers."""

    def __init__(self, parent=None, tiddler: dict = None):
        super().__init__(parent)
        self.original_title = tiddler.get("title", "") if tiddler else ""
        self.setWindowTitle("Edit Tiddler" if tiddler else "New Tiddler")
        self.setMinimumSize(700, 500)
        self._setup_ui(tiddler)

    def _setup_ui(self, tiddler: dict = None):
        layout = QVBoxLayout(self)

        # Form for title and tags
        form = QFormLayout()

        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Tiddler title")
        if tiddler:
            self.title_edit.setText(tiddler.get("title", ""))
        form.addRow("Title:", self.title_edit)

        self.tags_edit = QLineEdit()
        self.tags_edit.setPlaceholderText("tag1 [[tag with spaces]] tag2")
        if tiddler and tiddler.get("tags"):
            self.tags_edit.setText(self._tags_to_string(tiddler["tags"]))
        form.addRow("Tags:", self.tags_edit)

        layout.addLayout(form)

        # Text editor
        layout.addWidget(QLabel("Content:"))
        self.text_edit = QPlainTextEdit()
        self.text_edit.setPlaceholderText("Enter TiddlyWiki markup here...")
        self.text_edit.setStyleSheet("""
            QPlainTextEdit {
                font-family: 'SF Mono', Monaco, 'Courier New', monospace;
                font-size: 13px;
            }
        """)
        if tiddler:
            self.text_edit.setPlainText(tiddler.get("text", ""))
        layout.addWidget(self.text_edit, stretch=1)

        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.Save | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        # Focus title for new tiddlers, text for existing
        if tiddler:
            self.text_edit.setFocus()
        else:
            self.title_edit.setFocus()

    def _tags_to_string(self, tags: list[str]) -> str:
        """Convert tag list to TW tag string format."""
        parts = []
        for tag in tags:
            if " " in tag:
                parts.append(f"[[{tag}]]")
            else:
                parts.append(tag)
        return " ".join(parts)

    def _parse_tags(self, tags_str: str) -> list[str]:
        """Parse TW tag string to list."""
        tags = []
        i = 0
        while i < len(tags_str):
            if tags_str[i : i + 2] == "[[":
                end = tags_str.find("]]", i + 2)
                if end != -1:
                    tags.append(tags_str[i + 2 : end])
                    i = end + 2
                else:
                    i += 2
            elif tags_str[i].isspace():
                i += 1
            else:
                end = i
                while end < len(tags_str) and not tags_str[end].isspace():
                    end += 1
                tag = tags_str[i:end].strip()
                if tag:
                    tags.append(tag)
                i = end
        return tags

    def _on_save(self):
        title = self.title_edit.text().strip()
        if not title:
            QMessageBox.warning(self, "Missing Title", "Please enter a title.")
            self.title_edit.setFocus()
            return
        self.accept()

    def get_tiddler_data(self) -> dict:
        """Return the edited tiddler data."""
        return {
            "original_title": self.original_title,
            "title": self.title_edit.text().strip(),
            "text": self.text_edit.toPlainText(),
            "tags": self._parse_tags(self.tags_edit.text()),
        }


class TiddlyViewer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db: TiddlerDB | None = None
        self.current_tiddler: str | None = None  # Currently displayed tiddler
        self.history: list[str] = []  # Navigation history
        self.history_pos: int = -1  # Current position in history
        self._navigating_history = False  # Flag to prevent history duplication
        self.setWindowTitle("TiddlyWiki Viewer")
        self.setGeometry(100, 100, 1200, 800)

        self._setup_menu()
        self._setup_toolbar()
        self._setup_ui()
        self._setup_statusbar()

    def _setup_menu(self):
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("&File")

        open_action = QAction("&Open Database...", self)
        open_action.setShortcut(QKeySequence.Open)
        open_action.triggered.connect(self._open_database)
        file_menu.addAction(open_action)

        import_action = QAction("&Import JSON...", self)
        import_action.setShortcut(QKeySequence("Ctrl+I"))
        import_action.triggered.connect(self._import_json)
        file_menu.addAction(import_action)

        export_action = QAction("&Export JSON...", self)
        export_action.setShortcut(QKeySequence("Ctrl+Shift+E"))
        export_action.triggered.connect(self._export_json)
        file_menu.addAction(export_action)

        new_action = QAction("New &Database...", self)
        new_action.setShortcut(QKeySequence("Ctrl+Shift+N"))
        new_action.triggered.connect(self._new_database)
        file_menu.addAction(new_action)

        file_menu.addSeparator()

        quit_action = QAction("&Quit", self)
        quit_action.setShortcut(QKeySequence.Quit)
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        # View menu
        view_menu = menubar.addMenu("&View")

        all_tiddlers = QAction("Show &All Tiddlers", self)
        all_tiddlers.setShortcut(QKeySequence("Ctrl+Shift+A"))
        all_tiddlers.triggered.connect(self._show_all_tiddlers)
        view_menu.addAction(all_tiddlers)

        all_tags = QAction("Show All &Tags", self)
        all_tags.setShortcut(QKeySequence("Ctrl+Shift+T"))
        all_tags.triggered.connect(self._show_all_tags)
        view_menu.addAction(all_tags)

        # Navigate menu
        nav_menu = menubar.addMenu("&Navigate")

        self.back_action = QAction("&Back", self)
        self.back_action.setShortcut(QKeySequence("Alt+Left"))
        self.back_action.triggered.connect(self._go_back)
        self.back_action.setEnabled(False)
        nav_menu.addAction(self.back_action)

        self.forward_action = QAction("&Forward", self)
        self.forward_action.setShortcut(QKeySequence("Alt+Right"))
        self.forward_action.triggered.connect(self._go_forward)
        self.forward_action.setEnabled(False)
        nav_menu.addAction(self.forward_action)

        # Tiddler menu
        tiddler_menu = menubar.addMenu("&Tiddler")

        new_tiddler = QAction("&New Tiddler", self)
        new_tiddler.setShortcut(QKeySequence("Ctrl+N"))
        new_tiddler.triggered.connect(self._new_tiddler)
        tiddler_menu.addAction(new_tiddler)

        edit_tiddler = QAction("&Edit Tiddler", self)
        edit_tiddler.setShortcut(QKeySequence("Ctrl+E"))
        edit_tiddler.triggered.connect(self._edit_current_tiddler)
        tiddler_menu.addAction(edit_tiddler)

        tiddler_menu.addSeparator()

        delete_tiddler = QAction("&Delete Tiddler", self)
        delete_tiddler.setShortcut(QKeySequence("Ctrl+Shift+D"))
        delete_tiddler.triggered.connect(self._delete_current_tiddler)
        tiddler_menu.addAction(delete_tiddler)

    def _setup_toolbar(self):
        toolbar = QToolBar("Navigation")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        # Back button
        self.back_btn = QToolButton()
        self.back_btn.setText("◀")
        self.back_btn.setToolTip("Back (Alt+Left)")
        self.back_btn.clicked.connect(self._go_back)
        self.back_btn.setEnabled(False)
        toolbar.addWidget(self.back_btn)

        # Forward button
        self.forward_btn = QToolButton()
        self.forward_btn.setText("▶")
        self.forward_btn.setToolTip("Forward (Alt+Right)")
        self.forward_btn.clicked.connect(self._go_forward)
        self.forward_btn.setEnabled(False)
        toolbar.addWidget(self.forward_btn)

        toolbar.addSeparator()

        # New tiddler button
        new_btn = QToolButton()
        new_btn.setText("+ New")
        new_btn.setToolTip("New Tiddler (Ctrl+N)")
        new_btn.clicked.connect(self._new_tiddler)
        toolbar.addWidget(new_btn)

        # Edit button
        edit_btn = QToolButton()
        edit_btn.setText("✎ Edit")
        edit_btn.setToolTip("Edit Current Tiddler (Ctrl+E)")
        edit_btn.clicked.connect(self._edit_current_tiddler)
        toolbar.addWidget(edit_btn)

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(10, 10, 10, 10)

        # Search bar
        search_layout = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search tiddlers...")
        self.search_input.textChanged.connect(self._on_search)
        self.search_input.returnPressed.connect(self._on_search)
        search_layout.addWidget(self.search_input, stretch=1)

        self.search_mode = QComboBox()
        self.search_mode.addItems(["Title", "Text", "Tag"])
        self.search_mode.setFixedWidth(100)
        self.search_mode.currentIndexChanged.connect(self._on_search)
        search_layout.addWidget(self.search_mode)

        layout.addLayout(search_layout)

        # Splitter: results list | preview
        splitter = QSplitter(Qt.Horizontal)

        # Results list
        self.results_list = QListWidget()
        self.results_list.setMinimumWidth(250)
        self.results_list.itemClicked.connect(self._on_result_clicked)
        self.results_list.itemActivated.connect(self._on_result_clicked)
        self.results_list.itemDoubleClicked.connect(self._on_result_double_clicked)
        splitter.addWidget(self.results_list)

        # Preview pane
        self.preview = QWebEngineView()
        self.preview.setMinimumWidth(500)
        # Use custom page to intercept tw:// links
        self.tiddler_page = TiddlerPage(self.preview)
        self.tiddler_page.link_clicked_callback = self._show_tiddler
        self.tiddler_page.linkHovered.connect(self._on_link_hovered)
        self.preview.setPage(self.tiddler_page)
        self._show_welcome()
        splitter.addWidget(self.preview)

        # Set initial sizes (30% list, 70% preview)
        splitter.setSizes([300, 700])
        layout.addWidget(splitter)

    def _setup_statusbar(self):
        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)
        self._update_status()

    def _update_status(self):
        if self.db:
            count = self.db.count()
            self.statusbar.showMessage(f"Loaded: {count} tiddlers")
        else:
            self.statusbar.showMessage("No database loaded. Use File → Import JSON or Open Database.")

    # --- Menu actions ---

    @Slot()
    def _open_database(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Database", "", "SQLite Database (*.db);;All Files (*)"
        )
        if path:
            self._load_database(path)

    @Slot()
    def _new_database(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "New Database", "tiddlers.db", "SQLite Database (*.db)"
        )
        if path:
            self._load_database(path)

    @Slot()
    def _import_json(self):
        if not self.db:
            QMessageBox.warning(
                self,
                "No Database",
                "Please create or open a database first (File → New/Open).",
            )
            return

        path, _ = QFileDialog.getOpenFileName(
            self, "Import TiddlyWiki JSON", "", "JSON Files (*.json);;All Files (*)"
        )
        if path:
            try:
                count = self.db.import_json(path)
                QMessageBox.information(
                    self, "Import Complete", f"Imported {count} tiddlers."
                )
                self._update_status()
                self._show_all_tiddlers()
            except Exception as e:
                QMessageBox.critical(self, "Import Error", str(e))

    @Slot()
    def _export_json(self):
        if not self.db:
            QMessageBox.warning(self, "No Database", "No database loaded.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self, "Export TiddlyWiki JSON", "tiddlers.json", "JSON Files (*.json)"
        )
        if path:
            try:
                count = self.db.export_json(path)
                QMessageBox.information(
                    self, "Export Complete", f"Exported {count} tiddlers to:\n{path}"
                )
            except Exception as e:
                QMessageBox.critical(self, "Export Error", str(e))

    def _load_database(self, path: str):
        try:
            if self.db:
                self.db.close()
            self.db = TiddlerDB(path)
            self._update_status()
            self._show_all_tiddlers()
        except Exception as e:
            QMessageBox.critical(self, "Database Error", str(e))

    @Slot()
    def _show_all_tiddlers(self):
        if not self.db:
            return
        titles = self.db.all_titles()
        self._populate_results(titles)

    @Slot()
    def _show_all_tags(self):
        if not self.db:
            return
        tags = self.db.all_tags()
        self.results_list.clear()
        for tag in tags:
            item = QListWidgetItem(f"🏷 {tag}")
            item.setData(Qt.UserRole, ("tag", tag))
            self.results_list.addItem(item)

    # --- Search ---

    @Slot()
    def _on_search(self):
        if not self.db:
            return

        query = self.search_input.text().strip()
        if not query:
            self._show_all_tiddlers()
            return

        mode = self.search_mode.currentText()

        if mode == "Title":
            titles = self.db.search_title(query)
        elif mode == "Text":
            titles = self.db.search_text(query)
        else:  # Tag
            titles = self.db.search_tag(query)

        self._populate_results(titles)

    def _populate_results(self, titles: list[str]):
        self.results_list.clear()
        for title in titles:
            item = QListWidgetItem(title)
            item.setData(Qt.UserRole, ("tiddler", title))
            self.results_list.addItem(item)

    # --- Preview ---

    @Slot(QListWidgetItem)
    def _on_result_clicked(self, item: QListWidgetItem):
        data = item.data(Qt.UserRole)
        if not data:
            return

        type_, value = data
        if type_ == "tiddler":
            self._show_tiddler(value)
        elif type_ == "tag":
            # Show tiddlers with this tag
            self.search_mode.setCurrentText("Tag")
            self.search_input.setText(value)
            self._on_search()

    @Slot(QListWidgetItem)
    def _on_result_double_clicked(self, item: QListWidgetItem):
        """Double-click to edit a tiddler."""
        data = item.data(Qt.UserRole)
        if data and data[0] == "tiddler":
            self._show_tiddler(data[1])
            self._edit_current_tiddler()

    def _show_tiddler(self, title: str):
        if not self.db:
            return

        tiddler = self.db.get_tiddler(title)
        if not tiddler:
            self.preview.setHtml(f"<h1>Not Found</h1><p>Tiddler '{title}' not found.</p>")
            self.current_tiddler = None
            return

        # Update history (unless we're navigating via back/forward)
        if not self._navigating_history:
            # Truncate forward history if we're not at the end
            if self.history_pos < len(self.history) - 1:
                self.history = self.history[: self.history_pos + 1]
            # Add to history if it's different from current
            if not self.history or self.history[-1] != title:
                self.history.append(title)
                self.history_pos = len(self.history) - 1
        
        self._update_nav_buttons()
        self.current_tiddler = title
        html = render_tiddler(tiddler)
        self.preview.setHtml(html, QUrl("about:blank"))

    def _update_nav_buttons(self):
        """Update back/forward button enabled state."""
        can_back = self.history_pos > 0
        can_forward = self.history_pos < len(self.history) - 1
        self.back_action.setEnabled(can_back)
        self.forward_action.setEnabled(can_forward)
        self.back_btn.setEnabled(can_back)
        self.forward_btn.setEnabled(can_forward)

    @Slot()
    def _go_back(self):
        if self.history_pos > 0:
            self.history_pos -= 1
            self._navigating_history = True
            self._show_tiddler(self.history[self.history_pos])
            self._navigating_history = False
            self._select_in_list(self.history[self.history_pos])

    @Slot()
    def _go_forward(self):
        if self.history_pos < len(self.history) - 1:
            self.history_pos += 1
            self._navigating_history = True
            self._show_tiddler(self.history[self.history_pos])
            self._navigating_history = False
            self._select_in_list(self.history[self.history_pos])

    def _show_welcome(self):
        """Show welcome/empty state in preview."""
        html = """<!DOCTYPE html>
<html>
<head>
<style>
body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: flex;
    align-items: center;
    justify-content: center;
    height: 100vh;
    margin: 0;
    color: #888;
    background: #fafafa;
}
.welcome {
    text-align: center;
}
h1 { color: #666; font-weight: 300; }
p { margin: 0.5em 0; }
kbd {
    background: #eee;
    border: 1px solid #ddd;
    border-radius: 3px;
    padding: 2px 6px;
    font-family: inherit;
}
</style>
</head>
<body>
<div class="welcome">
<h1>TiddlyWiki Viewer</h1>
<p>Open or create a database to get started</p>
<p><kbd>Ctrl+N</kbd> New database · <kbd>Ctrl+O</kbd> Open · <kbd>Ctrl+I</kbd> Import JSON</p>
</div>
</body>
</html>"""
        self.preview.setHtml(html)

    @Slot(str)
    def _on_link_hovered(self, url: str):
        if url:
            self.statusbar.showMessage(url, 3000)

    # --- Tiddler CRUD ---

    @Slot()
    def _new_tiddler(self):
        if not self.db:
            QMessageBox.warning(
                self,
                "No Database",
                "Please create or open a database first.",
            )
            return

        dialog = TiddlerEditor(self)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_tiddler_data()
            
            # Check if title already exists
            if self.db.get_tiddler(data["title"]):
                QMessageBox.warning(
                    self,
                    "Title Exists",
                    f"A tiddler with title '{data['title']}' already exists.",
                )
                return

            self.db.save_tiddler(data["title"], data["text"], data["tags"])
            self._update_status()
            self._refresh_results()
            self._show_tiddler(data["title"])
            self._select_in_list(data["title"])

    @Slot()
    def _edit_current_tiddler(self):
        if not self.db:
            QMessageBox.warning(self, "No Database", "No database loaded.")
            return

        if not self.current_tiddler:
            QMessageBox.information(
                self, "No Tiddler Selected", "Please select a tiddler to edit."
            )
            return

        tiddler = self.db.get_tiddler(self.current_tiddler)
        if not tiddler:
            return

        dialog = TiddlerEditor(self, tiddler)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_tiddler_data()
            old_title = data["original_title"]
            new_title = data["title"]

            # Handle rename
            if old_title != new_title:
                if self.db.get_tiddler(new_title):
                    QMessageBox.warning(
                        self,
                        "Title Exists",
                        f"A tiddler with title '{new_title}' already exists.",
                    )
                    return
                self.db.delete_tiddler(old_title)

            self.db.save_tiddler(new_title, data["text"], data["tags"])
            self._update_status()
            self._refresh_results()
            self._show_tiddler(new_title)
            self._select_in_list(new_title)

    @Slot()
    def _delete_current_tiddler(self):
        if not self.db or not self.current_tiddler:
            return

        reply = QMessageBox.question(
            self,
            "Delete Tiddler",
            f"Are you sure you want to delete '{self.current_tiddler}'?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if reply == QMessageBox.Yes:
            self.db.delete_tiddler(self.current_tiddler)
            self.current_tiddler = None
            self._update_status()
            self._refresh_results()
            self._show_welcome()

    def _refresh_results(self):
        """Refresh the results list with current search/filter."""
        query = self.search_input.text().strip()
        if query:
            self._on_search()
        else:
            self._show_all_tiddlers()

    def _select_in_list(self, title: str):
        """Select a tiddler in the results list."""
        for i in range(self.results_list.count()):
            item = self.results_list.item(i)
            data = item.data(Qt.UserRole)
            if data and data[0] == "tiddler" and data[1] == title:
                self.results_list.setCurrentItem(item)
                break

    # --- Cleanup ---

    def closeEvent(self, event):
        if self.db:
            self.db.close()
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("TiddlyWiki Viewer")

    # Set up default database path
    window = TiddlyViewer()

    # Auto-load database if it exists in current directory
    default_db = Path("tiddlers.db")
    if default_db.exists():
        window._load_database(str(default_db))

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
