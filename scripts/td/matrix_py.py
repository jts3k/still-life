"""Control matrix editor in TD: the Table DAT /project1/sl/matrix mirrors config/matrix/<name>.tsv.

Edit cells in the table (blank = 0). Every edit is written back to the file, and the core picks the
file up within half a second. Switching the panel's Matrix field loads another file. The core also
reads files edited outside TD (Excel, a text editor); press the panel's 'Reload matrix' to pull those
into the table.
"""
import os

_loading = {"on": False}


def _root():
    return op("runtime").module._root  # noqa: F821  (set by the generated runtime shim)


def path(name):
    return os.path.join(_root(), "config", "matrix", f"{name}.tsv")


def load(name):
    """Fill the table from config/matrix/<name>.tsv (created by the core on first run)."""
    table = op("matrix")  # noqa: F821
    if table is None:
        return
    p = path(name)
    if not os.path.exists(p):
        print(f"[still, life] no matrix file {p}")
        return
    with open(p, encoding="utf-8") as f:
        rows = [ln.rstrip("\r\n").split("\t") for ln in f if ln.strip()]
    _loading["on"] = True
    try:
        table.clear()
        width = max(len(r) for r in rows)
        for r in rows:
            table.appendRow(r + [""] * (width - len(r)))
    finally:
        _loading["on"] = False
    table.store("matrix_name", name)


def on_table_change(dat):
    if _loading["on"]:
        return
    name = dat.fetch("matrix_name", "default", search=False)
    lines = ["\t".join(c.val.strip() for c in row) for row in dat.rows()]
    tmp = path(name) + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp, path(name))
