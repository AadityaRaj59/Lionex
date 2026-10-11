from pathlib import Path

files = [
    ("static/js/call_listener.js", 1, 115),
    ("static/js/call_listener.js", 230, 330),
    ("static/js/call.js", 1, 100),
    ("templates/profile.html", 1, 100),
]

for filename, start, end in files:
    path = Path(filename)
    print(f"\n{'=' * 20} {filename}:{start}-{end} {'=' * 20}")

    if not path.exists():
        print("FILE NOT FOUND")
        continue

    lines = path.read_text(encoding="utf-8").splitlines()
    for number in range(start, min(end, len(lines)) + 1):
        print(f"{number:4}: {lines[number - 1]}")
