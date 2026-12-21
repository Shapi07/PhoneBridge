import shutil
import time
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QInputDialog,
    QLineEdit,
    QListView,
    QListWidget,
    QListWidgetItem,
)

from core.media import inspect_media
from core.security import safe
from core.storage import kind
from translations.labels import tr
from ui.common import ask, box, button, combo, label, row, size, yes
from ui.viewer import viewer


def library(w, mode):
    lib = w.lib
    db = lib.db
    folder = lib.root
    query = QLineEdit()
    query.setPlaceholderText("Search files")
    sorts = ["Newest", "Name", "Size", "Capture date", "Oldest"]
    order = combo([tr(w, k) for k in sorts])
    cards = mode in ("Photos", "Videos", "Albums", "Favorites")
    albums = combo([r[0] for r in db.query("select name from albums order by name")])
    if mode == "Albums":
        albums.setCurrentText(w.album)
    grid = QListWidget()
    grid.setSelectionMode(QAbstractItemView.ExtendedSelection)
    if cards:
        grid.setViewMode(QListView.IconMode)
        grid.setResizeMode(QListView.Adjust)
        grid.setMovement(QListView.Static)
        grid.setIconSize(QSize(196, 146))
        grid.setGridSize(QSize(220, 218))
        grid.setWordWrap(True)
    summary = label("", "muted")
    detail = label()
    page = 0
    visible = []
    ticket = 0

    def selected():
        paths = [item.data(Qt.UserRole) for item in grid.selectedItems()]
        if not paths:
            raise ValueError(tr(w, "Select a file first"))
        return paths

    def reload(n=0):
        nonlocal ticket, page
        ticket += 1
        generation = w.gen
        current = ticket
        page = max(0, n)
        term = query.text().casefold()
        sort = sorts[order.currentIndex()]
        album = albums.currentText()
        base = folder
        grid.clear()
        summary.setText("…")

        def scan():
            tags = {}
            for p, t in db.query("select * from tags"):
                tags.setdefault(p, []).append(t)
            covers = dict(db.query("select * from albums"))
            paths = []
            for p in lib.scan(base, mode != "My Storage" or bool(term)):
                if term not in p.name.casefold():
                    continue
                labels = tags.get(str(p), [])
                if mode == "Favorites" and "★" not in labels:
                    continue
                if mode == "Albums" and album not in labels:
                    continue
                if mode in ("Videos", "Photos", "Documents") and kind(p) != mode:
                    continue
                stat = p.stat()
                date = time.strftime("%Y-%m-%d", time.localtime(stat.st_ctime))
                if sort == "Capture date" and kind(p) in ("Photos", "Videos"):
                    try:
                        date = (
                            inspect_media(p, w.cache)[1]
                            .get("date", "")
                            .replace(":", "-")
                            or date
                        )
                    except Exception:
                        pass
                key = {
                    "Name": p.name.lower(),
                    "Size": stat.st_size,
                    "Capture date": date,
                    "Newest": stat.st_ctime,
                    "Oldest": stat.st_ctime,
                }[sort]
                paths.append((p, key, date[:7], stat.st_size, "★" in labels))
            paths.sort(key=lambda x: x[1], reverse=sort not in ("Name", "Oldest"))
            if mode == "Albums":
                paths.sort(key=lambda x: str(x[0]) != covers.get(album))
            return paths

        def fill(paths):
            nonlocal visible
            if current != ticket:
                return
            visible = []
            summary.setText(
                f"{base}   ·   {len(paths)} {tr(w, 'items')}   ·   {page + 1}/{max(1, (len(paths) + 39) // 40)}"
            )
            prev.setEnabled(page > 0)
            nxt.setEnabled((page + 1) * 40 < len(paths))
            for p, _, date, total, star in paths[page * 40 : page * 40 + 40]:
                visible.append(p)
                item = QListWidgetItem(
                    ("★ " if star else "")
                    + ("📁 " if p.is_dir() else "")
                    + p.name
                    + ("\n" if cards else "     ")
                    + date
                    + "   "
                    + size(total)
                )
                item.setData(Qt.UserRole, p)
                item.setToolTip(str(p))
                grid.addItem(item)
                if cards and kind(p) in ("Photos", "Videos"):

                    def thumb(result, item=item):
                        if current != ticket or not result:
                            return
                        path, info = result
                        item.setIcon(QIcon(str(path)))
                        item.setToolTip(
                            item.toolTip()
                            + "\n"
                            + " · ".join(str(x) for x in info.values() if x)
                        )

                    def generate(p=p):
                        if current != ticket or generation != w.gen:
                            return
                        try:
                            return inspect_media(p, w.cache)
                        except Exception:
                            return None

                    w.work(generate, thumb)

        w.work(scan, fill)

    def open_item(item):
        nonlocal folder
        p = item.data(Qt.UserRole)
        if p.is_dir():
            folder = p
            query.clear()
            reload()
        elif kind(p) in ("Photos", "Videos"):
            viewer(w, visible, p)
        else:
            w.location(p)

    def up():
        nonlocal folder
        if folder != lib.root:
            folder = folder.parent
        reload()

    def create():
        name = ask(w, "Folder name")
        if name:
            lib.path(lib.rel(folder / safe(name))).mkdir()
            reload()

    def change(action):
        paths = selected()
        if action == "Rename":
            p = paths[0]
            name = ask(w, "Name", p.name)
            if name:
                lib.move(p, lib.path(lib.rel(p.with_name(safe(name)))))
        elif action == "Recycle":
            if not yes(w, tr(w, "Move to Recycle Bin?") + f" ({len(paths)})"):
                return
            for p in paths:
                lib.trash(p)
        elif action in ("Copy", "Move", "Export"):
            dest = QFileDialog.getExistingDirectory(w, action, str(folder))
            if not dest:
                return

            def transfer():
                for p in paths:
                    q = Path(dest) / p.name
                    if action != "Export":
                        q = lib.path(lib.rel(q))
                    if q.exists():
                        raise FileExistsError(q.name)
                    if action == "Move":
                        lib.move(p, q)
                    else:
                        if p.is_dir():
                            raise ValueError(tr(w, "Select files to copy"))
                        with p.open("rb") as src, q.open("xb") as dst:
                            shutil.copyfileobj(src, dst)

            w.work(transfer, lambda _: reload())
            return
        elif action == "Share":
            w.share(paths)
        elif action == "Album":
            a, ok = QInputDialog.getItem(
                w,
                "Album",
                tr(w, "Choose album"),
                [albums.itemText(i) for i in range(albums.count())],
                0,
                False,
            )
            if not ok:
                return
            for p in paths:
                if kind(p) in ("Photos", "Videos"):
                    lib.tag(p, a)
        elif action == "Cover":
            db.query(
                "update albums set cover=? where name=?",
                str(paths[0]),
                albums.currentText(),
            )
        else:
            for p in paths:
                tag = "★" if action == "★" else albums.currentText()
                if tag in lib.tags(p):
                    db.query("delete from tags where path=? and tag=?", str(p), tag)
                elif action == "★":
                    lib.tag(p, tag)
        reload(page)

    def edit(action):
        old = albums.currentText()
        if action == "Delete":
            if not old or not yes(w, "Delete album links?"):
                return
            db.query("delete from tags where tag=?", old)
            db.query("delete from albums where name=?", old)
            w.album = ""
        else:
            name = ask(w, "Album name", old if action == "Rename" else "")
            if not name or name == "★":
                return
            if action == "Rename" and old:
                db.query("update albums set name=? where name=?", name, old)
                db.query("update tags set tag=? where tag=?", name, old)
            else:
                db.query("insert into albums values(?,null)", name)
            w.album = name
        w.render()

    prev = button("←", lambda: reload(page - 1))
    nxt = button("→", lambda: reload(page + 1))
    top = row(query, order, button("Search", reload), prev, nxt)
    blocks = [top]
    if mode == "Albums":
        blocks.append(
            row(
                albums,
                button("+ Album", lambda: edit("Add")),
                button("Rename", lambda: edit("Rename")),
                button("Delete", lambda: edit("Delete")),
                button("Cover", lambda: change("Cover")),
                button("Remove", lambda: change("Remove")),
            )
        )
    if mode == "My Storage":
        blocks.append(
            row(
                button("↑ Parent", up),
                button("+ Folder", create),
                button("Import files", lambda: w.pick(folder, reload), True),
                button("Refresh", reload),
            )
        )
    actions = ["★", "Album", "Share", "Rename", "Move", "Copy", "Export", "Recycle"]
    grid.itemDoubleClicked.connect(open_item)
    grid.currentItemChanged.connect(
        lambda i, _: detail.setText(i.toolTip() if i else "")
    )
    query.returnPressed.connect(reload)
    order.currentIndexChanged.connect(lambda: reload())
    albums.currentIndexChanged.connect(lambda: reload())
    reload()
    return box(
        *blocks,
        summary,
        grid,
        detail,
        row(*(button(a, lambda a=a: change(a)) for a in actions)),
    )
