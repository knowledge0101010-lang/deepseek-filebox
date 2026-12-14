"""Security-default tests: secret files never stored, extract cannot escape."""
from __future__ import annotations

import hashlib
import sqlite3
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"


def run(script: str, *args: str) -> str:
    proc = subprocess.run([sys.executable, str(TOOLS / script), *args],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    assert proc.returncode == 0, f"{script} failed\n{proc.stdout}\n{proc.stderr}"
    return proc.stdout


def test_secret_files_are_indexed_but_never_stored(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "app.py").write_text("print('hi')\n", encoding="utf-8")
    (src / ".env").write_text("TOKEN=should-not-be-stored\n", encoding="utf-8")
    (src / "key.pem").write_text("-----BEGIN-----\n", encoding="utf-8")
    db = tmp_path / "box.db"

    run("filebox_build.py", "--phase", "all", "--sources", f"{src}=test",
        "--db", str(db))

    con = sqlite3.connect(db)
    kinds = dict(con.execute("SELECT rel, kind FROM entries"))
    stored = [r[0] for r in con.execute("SELECT data FROM contents")]
    con.close()
    assert kinds[".env"] == "blob" and kinds["key.pem"] == "blob", kinds
    assert all(b"should-not-be-stored" not in (d or b"") for d in stored)


def test_extract_refuses_paths_escaping_output_dir(tmp_path):
    db = tmp_path / "box.db"
    data = b"payload\n"
    digest = hashlib.sha256(data).hexdigest()
    con = sqlite3.connect(db)
    con.executescript(
        "CREATE TABLE contents(hash TEXT PRIMARY KEY, size INTEGER, kind TEXT, data BLOB);"
        "CREATE TABLE entries(id INTEGER PRIMARY KEY, src TEXT UNIQUE, tag TEXT,"
        " rel TEXT, kind TEXT, size INTEGER, hash TEXT, has_content INTEGER DEFAULT 0);")
    con.execute("INSERT INTO contents VALUES(?,?,?,?)",
                (digest, len(data), "text", data))
    con.execute("INSERT INTO entries(src,tag,rel,kind,size,hash,has_content)"
                " VALUES(?,?,?,?,?,?,1)",
                ("evil", "tag", "../../evil.txt", "src", len(data), digest))
    con.execute("INSERT INTO entries(src,tag,rel,kind,size,hash,has_content)"
                " VALUES(?,?,?,?,?,?,1)",
                ("good", "tag", "good.txt", "src", len(data), digest))
    con.commit()
    con.close()

    out = tmp_path / "out"
    run("filebox_query.py", "extract", "--db", str(db), str(out))

    assert (out / "tag" / "good.txt").read_bytes() == data
    assert not (tmp_path / "evil.txt").exists()
