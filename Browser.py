#!/usr/bin/env python3

import sys
import os
import json
from urllib.parse import urlparse

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QLineEdit, QToolBar,
    QTabWidget, QMessageBox, QListWidget,
    QDialog, QPushButton, QVBoxLayout, QAction
)
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtCore import QUrl

APP_NAME = "PATBRO"
BOOKMARKS_FILE = "bookmarks.json"

# ------------------ HOMEPAGE HTML HACKER STYLE ------------------
HOMEPAGE_HTML = """
<!DOCTYPE html>
<html>
<head>
<title>PATBRO</title>
<style>
body {
    background-color: #000;
    color: #00ff00;
    font-family: 'Courier New', monospace;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    height: 100vh;
    margin: 0;
}
h1 {
    font-size: 64px;
    margin-bottom: 20px;
}
#searchbox {
    width: 50%;
    padding: 10px;
    font-size: 18px;
    background-color: #111;
    border: 2px solid #00ff00;
    color: #00ff00;
}
#searchbox:focus {
    outline: none;
    border-color: #ff00ff;
}
</style>
</head>
<body>
<h1>PATBRO</h1>
<input type="text" id="searchbox" placeholder="Type here..." onkeypress="if(event.key==='Enter'){window.location.href='https://www.google.com/search?q='+this.value;}">
</body>
</html>
"""

# ------------------ BOOKMARK UTILS ------------------

def ensure_bookmarks_file():
    if not os.path.exists(BOOKMARKS_FILE):
        with open(BOOKMARKS_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)


def load_bookmarks():
    ensure_bookmarks_file()
    with open(BOOKMARKS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_bookmarks(data):
    with open(BOOKMARKS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# ------------------ BROWSER VIEW ------------------

class BrowserView(QWebEngineView):
    def __init__(self, new_tab_callback=None):
        super().__init__()
        self.new_tab_callback = new_tab_callback

    def createWindow(self, _type):
        if self.new_tab_callback:
            return self.new_tab_callback()
        return super().createWindow(_type)

# ------------------ BOOKMARK DIALOG ------------------

class BookmarkDialog(QDialog):
    def __init__(self, bookmarks, parent=None):
        super().__init__(parent)
        self.setWindowTitle("PATBRO - Bookmarks")
        self.resize(400, 300)

        layout = QVBoxLayout()
        self.listw = QListWidget()

        for bm in bookmarks:
            self.listw.addItem(f"{bm['title']} - {bm['url']}")

        layout.addWidget(self.listw)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.close)
        layout.addWidget(btn_close)

        self.setLayout(layout)

# ------------------ MAIN WINDOW ------------------

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1200, 800)

        self.bookmarks = load_bookmarks()
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.update_urlbar)
        self.setCentralWidget(self.tabs)

        self.init_toolbar()
        self.add_new_tab(home=True)

    # -------- Toolbar --------

    def init_toolbar(self):
        navtb = QToolBar("PATBRO Navigation")
        self.addToolBar(navtb)

        back_btn = QAction("◀", self)
        back_btn.triggered.connect(self.go_back)
        navtb.addAction(back_btn)

        forward_btn = QAction("▶", self)
        forward_btn.triggered.connect(self.go_forward)
        navtb.addAction(forward_btn)

        reload_btn = QAction("⟳", self)
        reload_btn.triggered.connect(self.reload_page)
        navtb.addAction(reload_btn)

        home_btn = QAction("🏠", self)
        home_btn.triggered.connect(lambda: self.add_new_tab(home=True))
        navtb.addAction(home_btn)

        navtb.addSeparator()

        # Bara de cautare din toolbar
        self.urlbar = QLineEdit()
        self.urlbar.setPlaceholderText("Type search or site (e.g. youtube)")
        self.urlbar.returnPressed.connect(self.navigate_to_special)
        navtb.addWidget(self.urlbar)

        newtab_btn = QAction("+ Tab", self)
        newtab_btn.triggered.connect(lambda: self.add_new_tab(home=True))
        navtb.addAction(newtab_btn)

        bookmark_btn = QAction("☆", self)
        bookmark_btn.triggered.connect(self.add_bookmark)
        navtb.addAction(bookmark_btn)

        show_bm_btn = QAction("Bookmarks", self)
        show_bm_btn.triggered.connect(self.show_bookmarks)
        navtb.addAction(show_bm_btn)

    # -------- Tab Handling --------

    def add_new_tab(self, url=None, home=False):
        view = BrowserView(new_tab_callback=self.create_new_tab_from_link)
        i = self.tabs.addTab(view, "PATBRO")
        self.tabs.setCurrentIndex(i)
        view.urlChanged.connect(lambda _: self.update_urlbar())
        view.titleChanged.connect(lambda title: self.tabs.setTabText(i, title[:40]))

        if home:
            view.setHtml(HOMEPAGE_HTML)
        elif url:
            view.load(QUrl(url))

    def create_new_tab_from_link(self):
        view = BrowserView(new_tab_callback=self.create_new_tab_from_link)
        i = self.tabs.addTab(view, "PATBRO")
        self.tabs.setCurrentIndex(i)
        return view

    def close_tab(self, index):
        if self.tabs.count() > 1:
            self.tabs.removeTab(index)

    def current_view(self):
        return self.tabs.currentWidget()

    # -------- Navigation --------

    def go_back(self):
        if self.current_view():
            self.current_view().back()

    def go_forward(self):
        if self.current_view():
            self.current_view().forward()

    def reload_page(self):
        if self.current_view():
            self.current_view().reload()

    # -------- Search in toolbar --------

    def navigate_to_special(self):
        text = self.urlbar.text().strip().lower()
        if not text:
            return

        # Shortcut sites
        if "youtube" in text:
            url = "https://www.youtube.com"
        elif "github" in text:
            url = "https://github.com"
        else:
            # fallback search
            url = f"https://duckduckgo.com/?q={text.replace(' ', '+')}"

        self.current_view().load(QUrl(url))

    def update_urlbar(self):
        if self.current_view():
            self.urlbar.setText(self.current_view().url().toString())

    # -------- Bookmarks --------

    def add_bookmark(self):
        view = self.current_view()
        if not view:
            return
        url = view.url().toString()
        title = view.title() or url
        for bm in self.bookmarks:
            if bm["url"] == url:
                QMessageBox.information(self, "PATBRO", "Already exists.")
                return
        self.bookmarks.append({"title": title, "url": url})
        save_bookmarks(self.bookmarks)
        QMessageBox.information(self, "PATBRO", "Added.")

    def show_bookmarks(self):
        dlg = BookmarkDialog(self.bookmarks, self)
        dlg.exec_()

# ------------------ RUN ------------------

def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
