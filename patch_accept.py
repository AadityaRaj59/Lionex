
from pathlib import Path
from datetime import datetime
import shutil

file_path = Path("run.py")
source = file_path.read_text(encoding="utf-8")

if "from pathlib import Path" in source:
    print("Path import already exists; no changes made.")
else:
    backup = file_path.with_name(
        f"run.py.bak-{datetime.now():%Y%m%d-%H%M%S}"
    )
    shutil.copy2(file_path, backup)

    anchor = "import requests\n"
    if source.count(anchor) != 1:
        raise SystemExit("ABORTED: expected import anchor not found uniquely.")

    source = source.replace(
        anchor,
        anchor + "from pathlib import Path\n",
        1,
    )
    file_path.write_text(source, encoding="utf-8")
    print(f"Added Path import. Backup: {backup}")

