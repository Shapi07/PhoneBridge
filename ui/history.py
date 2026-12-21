import shutil
from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QLineEdit, QListWidget

from core.storage import kind
from translations.labels import tr
from ui.common import box, button, combo, label, row, size, table, yes


def history(w):
    query = QLineEdit()
    query.setPlaceholderText("Search")
    filters = ["All", "↑", "↓", "OK", "Interrupted"]
    filt = combo([tr(w, k) for k in filters])
    t = table(
        [
            "ID",
            "Date",
            "Name",
            "Bytes",
            "Type",
            "Direction",
            "Device",
            "Time (s)",
            "Status",
            "Path",
            "SHA-256",
        ],
        w.db.query("select rowid,* from history"),
    )

    def apply():
        for i in range(t.rowCount()):
            fields = [t.item(i, j).text() for j in range(t.columnCount())]
            t.setRowHidden(
                i,
                query.text().lower() not in " ".join(fields).lower()
                or filters[filt.currentIndex()] != "All"
                and filters[filt.currentIndex()] not in fields,
            )

    query.textChanged.connect(apply)
    filt.currentTextChanged.connect(apply)

    def remove(all=False):
        if not yes(w, "Delete history records only?"):
            return
        if all:
            w.db.query("delete from history")
        else:
            for i in t.selectionModel().selectedRows():
                w.db.query(
                    "delete from history where rowid=?", int(t.item(i.row(), 0).text())
                )
        w.render()

    def show():
        if t.currentRow() >= 0:
            w.location(Path(t.item(t.currentRow(), 9).text()))

    return box(
        row(query, filt),
        t,
        row(
            button("Open File Location", show),
            button("Remove", remove),
            button("Clear history", lambda: remove(True)),
        ),
    )


def trash(w):
    lib = w.lib
    t = table(["ID", "Original location"], lib.bin_rows())
    t.hideColumn(0)

    def act(empty=False):
        if empty:
            if not yes(w, "Permanently delete everything in Recycle Bin?"):
                return
            for i, _ in lib.bin_rows():
                p = lib.bin / i
                if p.is_dir():
                    shutil.rmtree(p)
                else:
                    p.unlink()
                w.db.query("delete from trash where id=?", i)
        else:
            for i in t.selectionModel().selectedRows():
                lib.restore(t.item(i.row(), 0).text())
        w.render()

    return box(
        t, row(button("Restore", act, True), button("Empty bin", lambda: act(True)))
    )


def analytics(w):
    import pyqtgraph as pg

    lib = w.lib
    plot = pg.PlotWidget()
    info = label("Scanning…", "card")
    files = QListWidget()
    paths = []
    mode = combo(
        [
            tr(w, k)
            for k in [
                "Categories · MB",
                "Daily usage · MB",
                "Duplicates",
                "Backup history",
            ]
        ]
    )

    def scan():
        totals = {}
        values = []
        for p in lib.scan():
            n = p.stat().st_size
            g = totals.setdefault(kind(p), [0, 0])
            g[0] += 1
            g[1] += n
            values.append((n, str(p)))
        return totals, sorted(values, reverse=True)[:25], shutil.disk_usage(lib.root)

    def display(data):
        totals, values, disk = data
        used = sum(v[1] for v in totals.values())
        w.db.query("replace into usage values(date('now','localtime'),?)", used)
        info.setText(
            f"{tr(w, 'Disk')} {size(disk.total)}    {tr(w, 'Free')} {size(disk.free)}    {tr(w, 'Library')} {size(used)}\n"
            + "    ".join(
                f"{tr(w, k)}  {v[0]} · {size(v[1])}" for k, v in totals.items()
            )
        )
        files.clear()
        files.addItems([size(n) + "   " + p for n, p in values])
        if mode.currentIndex() == 0:
            ticks = list(totals)
            plot.addItem(
                pg.BarGraphItem(
                    x=list(range(len(ticks))),
                    width=0.6,
                    height=[v[1] / 1e6 for v in totals.values()],
                    brush="#6366f1",
                )
            )
        else:
            rows = w.db.query("select * from usage order by day")
            ticks = [r[0] for r in rows]
            plot.plot([r[1] / 1e6 for r in rows], pen="#22d3ee", symbol="o")
        plot.getAxis("bottom").setTicks([list(enumerate(tr(w, k) for k in ticks))])

    def groups(gs):
        info.setText(
            tr(w, "Potential savings")
            + "   "
            + size(sum(g[0].stat().st_size * (len(g) - 1) for g in gs))
        )
        for n, g in enumerate(gs):
            for p in g:
                paths.append(p)
                files.addItem(f"{n + 1}   {p}")

    def change():
        paths.clear()
        files.clear()
        plot.clear()
        plot.setVisible(mode.currentIndex() < 2)
        remove.setVisible(mode.currentIndex() == 2)
        info.setText("…")
        if mode.currentIndex() < 2:
            w.work(scan, display)
        elif mode.currentIndex() == 2:
            w.work(lib.duplicates, groups)
        else:
            info.setText(tr(w, "Date · destination · files"))
            files.addItems(
                [
                    "   ".join(map(str, r))
                    for r in w.db.query("select * from backups order by date desc")
                ]
            )

    def backup(restore):
        path = QFileDialog.getExistingDirectory(w, "PhoneBridge Backup")
        if path and yes(
            w,
            "Restore missing files only?"
            if restore
            else "Update PhoneBridge Backup here? Changed backup files will be replaced.",
        ):
            info.setText(tr(w, "Copying…"))
            w.work(
                lambda: lib.backup(Path(path) / "PhoneBridge Backup", restore),
                lambda n: info.setText(f"{tr(w, 'Verified')} {n} {tr(w, 'files')}"),
            )

    def recycle():
        if files.currentRow() >= 0 and yes(w, "Recycle selected copy?"):
            lib.trash(paths[files.currentRow()])
            change()

    remove = button("Recycle selected", recycle)
    mode.currentIndexChanged.connect(change)
    change()
    return box(
        mode,
        info,
        plot,
        files,
        row(
            remove,
            button("Backup", lambda: backup(False)),
            button("Restore", lambda: backup(True)),
        ),
    )
