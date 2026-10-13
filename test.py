
from pathlib import Path
from datetime import datetime
import shutil

path = Path("templates/dashboard.html")
source = path.read_text(encoding="utf-8")

script_tag = '''<script src="{{ url_for('static', filename='js/dashboard.js') }}" defer></script>'''

if "js/dashboard.js" in source:
    print("dashboard.js is already referenced. No changes made.")
    raise SystemExit(0)

anchor = '<script src="{{ url_for("static", filename="js/csrf.js") }}"></script>'

if source.count(anchor) != 1:
    raise SystemExit("ABORTED: expected script anchor not found uniquely.")

backup = path.with_name(
    f"dashboard.html.bak-{datetime.now():%Y%m%d-%H%M%S}"
)
shutil.copy2(path, backup)

source = source.replace(
    anchor,
    anchor + "\n" + script_tag,
    1,
)
path.write_text(source, encoding="utf-8")

print("Carousel script reference added.")
print(f"Backup created: {backup}")

