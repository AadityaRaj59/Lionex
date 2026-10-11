
from pathlib import Path
import ast
import shutil
import subprocess
import sys

ROOT = Path("/mnt/c/Lionex")
RUN = ROOT / "run.py"
TEMPLATES = ROOT / "templates"
CSS = ROOT / "static" / "css"

TEMPLATES.mkdir(exist_ok=True)
CSS.mkdir(parents=True, exist_ok=True)

source = RUN.read_text(encoding="utf-8")

# Replace only the search route section.
start = source.find("#  USER SEARCH")
if start == -1:
    start = source.find("# USER SEARCH")

end = source.find("# RESET PASSWORD", start)
if start == -1 or end == -1:
    sys.exit("ERROR: Search route boundaries not found. No files changed.")

backup = Path("/tmp/run.py.before_people_search")
if not backup.exists():
    shutil.copy2(RUN, backup)

new_routes = r'''
# USER SEARCH
@app.route("/search-user", methods=["POST"])
def search_user():
    if "user" not in session:
        return redirect(url_for("login"))

    query = request.form.get("username", "").strip()
    if not query:
        return redirect(url_for("dashboard"))

    return redirect(url_for("people_search", q=query))


@app.route("/people-search", methods=["GET"])
def people_search():
    if "user" not in session:
        return redirect(url_for("login"))

    query = request.args.get("q", "").strip()
    users = []

    if query:
        # Treat underscores as spaces so Aman Barnwal can match
        # usernames such as aman_barnwal or barnwal_aman.
        normalized = query.replace("_", " ").lower()
        terms = list(dict.fromkeys(normalized.split()))[:8]

        if terms:
            conditions = []
            params = []

            for term in terms:
                conditions.append("""
                    (
                        LOWER(REPLACE(COALESCE(username, ''), '_', ' '))
                            LIKE %s
                        OR
                        LOWER(COALESCE(name, '')) LIKE %s
                    )
                """)
                pattern = f"%{term}%"
                params.extend([pattern, pattern])

            sql = """
                SELECT username, name, profile_pic
                FROM users
                WHERE
                    """ + " AND ".join(conditions) + """
                    AND username <> %s
                    AND COALESCE(banned, 0) = 0
                    AND COALESCE(deleted, 0) = 0
                    AND COALESCE(hidden, 0) = 0
                ORDER BY
                    CASE
                        WHEN LOWER(username) = %s THEN 0
                        WHEN LOWER(COALESCE(name, '')) = %s THEN 1
                        ELSE 2
                    END,
                    username ASC
                LIMIT 50
            """

            params.extend([
                session["user"],
                query.lower().replace(" ", "_"),
                query.lower(),
            ])

            conn = db()
            try:
                users = conn.execute(sql, tuple(params)).fetchall()
            finally:
                conn.close()

    return render_template(
        "people_search.html",
        user=session["user"],
        query=query,
        users=users,
    )

'''

updated = source[:start] + new_routes + source[end:]

try:
    ast.parse(updated)
except SyntaxError as exc:
    sys.exit(f"ERROR: run.py validation failed: {exc}")

template = r'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Find People | Lionex</title>
    <link rel="stylesheet"
          href="{{ url_for('static', filename='css/people_search.css') }}">
    <script src="{{ url_for('static', filename='js/csrf.js') }}" defer></script>
</head>
<body>
    <header class="page-header">
        <a class="brand" href="{{ url_for('dashboard') }}">LIONEX</a>
        <a class="back-link" href="{{ url_for('dashboard') }}">← Dashboard</a>
    </header>

    <main class="page-content">
        <section class="intro">
            <p class="eyebrow">YOUR COMMUNITY</p>
            <h1>Find people</h1>
            <p>Search by name or username to discover people on Lionex.</p>

            <form class="search-form" method="POST"
                  action="{{ url_for('search_user') }}">
                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
                <input type="search" name="username"
                       value="{{ query }}"
                       placeholder="Try Aman Barnwal or barnwal_aman"
                       aria-label="Search by name or username"
                       required maxlength="100">
                <button type="submit">Search</button>
            </form>
        </section>

        {% if query %}
        <section class="results-section">
            <div class="results-heading">
                <div>
                    <h2>Search results</h2>
                    <p>Matches for <strong>{{ query }}</strong></p>
                </div>
                <span class="result-count">{{ users|length }} found</span>
            </div>

            {% if users %}
            <div class="people-grid">
                {% for person in users %}
                <article class="person-card">
                    <a class="person-profile"
                       href="{{ url_for('profile', username=person.username) }}">
                        {% if person.profile_pic %}
                            <img class="avatar"
                                 src="{{ person.profile_pic }}"
                                 alt=""
                                 loading="lazy">
                        {% else %}
                            <span class="avatar avatar-fallback">
                                {{ (person.name or person.username)[0]|upper }}
                            </span>
                        {% endif %}

                        <span class="person-details">
                            <strong>{{ person.name or person.username }}</strong>
                            <span class="handle">@{{ person.username }}</span>
                        </span>
                    </a>

                    <form method="POST"
                          action="{{ url_for('send_request', username=person.username) }}">
                        <input type="hidden" name="csrf_token"
                               value="{{ csrf_token() }}">
                        <button class="add-button" type="submit">
                            Add Friend
                        </button>
                    </form>
                </article>
                {% endfor %}
            </div>
            {% else %}
            <div class="empty-state">
                <div class="empty-icon">⌕</div>
                <h3>No people found</h3>
                <p>Try a different name, part of a name, or username.</p>
            </div>
            {% endif %}
        </section>
        {% else %}
        <section class="empty-state initial-state">
            <div class="empty-icon">⌕</div>
            <h3>Who are you looking for?</h3>
            <p>Enter a name or username above to find people.</p>
        </section>
        {% endif %}
    </main>
</body>
</html>
'''

style = r'''* {
    box-sizing: border-box;
}

:root {
    color-scheme: light;
    font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    color: #171717;
    background: #f5f6f8;
}

body {
    margin: 0;
    min-height: 100vh;
}

.page-header {
    min-height: 76px;
    padding: 0 clamp(20px, 6vw, 84px);
    background: #090909;
    color: #fff;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
}

.brand {
    color: #fff;
    font-size: 24px;
    font-weight: 800;
    letter-spacing: 7px;
    text-decoration: none;
}

.back-link {
    color: #e5e5e5;
    text-decoration: none;
    font-size: 14px;
}

.back-link:hover {
    color: #fff;
}

.page-content {
    width: min(100% - 36px, 1050px);
    margin: 44px auto 80px;
}

.intro {
    padding: clamp(22px, 4vw, 38px);
    background: #fff;
    border: 1px solid #e8e8eb;
    border-radius: 24px;
    box-shadow: 0 8px 30px rgba(0, 0, 0, .035);
}

.eyebrow {
    margin: 0 0 10px;
    color: #6b6b76;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 2px;
}

h1 {
    margin: 0;
    font-size: clamp(30px, 5vw, 42px);
    letter-spacing: -1.5px;
}

.intro > p:not(.eyebrow) {
    margin: 12px 0 24px;
    color: #6b6b76;
    line-height: 1.6;
}

.search-form {
    display: flex;
    gap: 10px;
}

.search-form input {
    min-width: 0;
    flex: 1;
    height: 50px;
    padding: 0 16px;
    border: 1px solid #dedee4;
    border-radius: 14px;
    outline: none;
    font: inherit;
}

.search-form input:focus {
    border-color: #777;
    box-shadow: 0 0 0 3px rgba(0, 0, 0, .06);
}

.search-form button,
.add-button {
    border: 0;
    border-radius: 12px;
    background: #090909;
    color: white;
    font: inherit;
    font-weight: 700;
    cursor: pointer;
    transition: transform .15s ease, background .15s ease;
}

.search-form button {
    padding: 0 24px;
}

.search-form button:hover,
.add-button:hover {
    background: #303030;
}

.search-form button:active,
.add-button:active {
    transform: scale(.98);
}

.results-section {
    margin-top: 34px;
}

.results-heading {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    margin-bottom: 18px;
}

.results-heading h2 {
    margin: 0;
    font-size: 22px;
}

.results-heading p {
    margin: 7px 0 0;
    color: #70707a;
    font-size: 14px;
}

.result-count {
    color: #60606a;
    background: #e9e9ed;
    border-radius: 99px;
    padding: 8px 12px;
    font-size: 12px;
    white-space: nowrap;
}

.people-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px;
}

.person-card {
    min-width: 0;
    padding: 18px;
    display: flex;
    align-items: center;
    gap: 12px;
    justify-content: space-between;
    background: #fff;
    border: 1px solid #e7e7eb;
    border-radius: 18px;
    box-shadow: 0 5px 20px rgba(0, 0, 0, .025);
}

.person-profile {
    min-width: 0;
    display: flex;
    align-items: center;
    gap: 12px;
    color: inherit;
    text-decoration: none;
}

.person-profile:hover strong {
    text-decoration: underline;
}

.avatar {
    display: block;
    flex: 0 0 52px;
    width: 52px;
    height: 52px;
    object-fit: cover;
    border-radius: 50%;
    background: #111;
}

.avatar-fallback {
    display: grid;
    place-items: center;
    color: #fff;
    font-size: 21px;
    font-weight: 700;
}

.person-details {
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 5px;
}

.person-details strong,
.handle {
    overflow-wrap: anywhere;
}

.person-details strong {
    font-size: 15px;
}

.handle {
    color: #73737d;
    font-size: 13px;
}

.person-card form {
    flex: 0 0 auto;
}

.add-button {
    padding: 11px 13px;
    font-size: 12px;
}

.empty-state {
    margin-top: 20px;
    padding: 46px 20px;
    text-align: center;
    background: #fff;
    border: 1px solid #e8e8eb;
    border-radius: 20px;
}

.initial-state {
    margin-top: 24px;
}

.empty-icon {
    color: #777;
    font-size: 40px;
}

.empty-state h3 {
    margin: 10px 0;
}

.empty-state p {
    margin: 0;
    color: #73737d;
    line-height: 1.6;
}

@media (max-width: 720px) {
    .page-content {
        margin-top: 24px;
    }

    .people-grid {
        grid-template-columns: 1fr;
    }

    .person-card {
        padding: 14px;
    }
}

@media (max-width: 420px) {
    .page-header {
        min-height: 64px;
    }

    .brand {
        font-size: 19px;
        letter-spacing: 4px;
    }

    .search-form {
        flex-direction: column;
    }

    .search-form button {
        height: 46px;
    }

    .person-card {
        flex-wrap: wrap;
    }

    .person-card form {
        width: 100%;
    }

    .add-button {
        width: 100%;
    }
}
'''

# Validate the template's route endpoint names against the existing app.
required_routes = [
    "def profile(",
    "def send_request(",
]
for route in required_routes:
    if route not in source:
        sys.exit(f"ERROR: Required existing route not found: {route}")

# Write the three intended files.
RUN.write_text(updated, encoding="utf-8")
(TEMPLATES / "people_search.html").write_text(template, encoding="utf-8")
(CSS / "people_search.css").write_text(style, encoding="utf-8")

result = subprocess.run(
    [sys.executable, "-m", "py_compile", str(RUN)],
    cwd=ROOT,
)
if result.returncode:
    shutil.copy2(backup, RUN)
    sys.exit("ERROR: Compilation failed; run.py restored from backup.")

print("SUCCESS: Dedicated people-search page created.")
print("Updated: run.py")
print("Created: templates/people_search.html")
print("Created: static/css/people_search.css")
print("Python compilation passed.")
print("Restart Flask, then search for Aman Barnwal.")

