#!/usr/bin/env python3
"""Safely redesign Lionex Pulse UI in an existing Lionex checkout.
Run from /mnt/c/Lionex: python apply_pulse_redesign.py
Creates backups before touching any files.
"""
from pathlib import Path
from datetime import datetime
import shutil
import re
import sys

ROOT = Path.cwd()
required = [ROOT / "run.py", ROOT / "routes" / "pulse.py", ROOT / "templates" / "components" / "sidebar.html"]
missing = [str(p) for p in required if not p.is_file()]
if missing:
    raise SystemExit("Run this script from the Lionex repository root. Missing: " + ", ".join(missing))

pulse_route = ROOT / "routes" / "pulse.py"
template_path = ROOT / "templates" / "pulse.html"
css_path = ROOT / "static" / "css" / "pulse.css"

backup_dir = Path.home() / ("lionex-pulse-ui-backup-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
backup_dir.mkdir(parents=True, exist_ok=False)
for p in [pulse_route, template_path, css_path]:
    if p.exists():
        backup = backup_dir / p.relative_to(ROOT)
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, backup)

route_src = pulse_route.read_text(encoding="utf-8")

# Add imports required to derive popular topics from real post/reel content.
if "from collections import Counter" not in route_src:
    anchor = "from datetime import datetime, timezone"
    if route_src.count(anchor) != 1:
        raise SystemExit("Unexpected routes/pulse.py import block; backups created, no files changed.")
    route_src = route_src.replace(anchor, anchor + "\nfrom collections import Counter\nimport re", 1)

# Include existing reel hashtag metadata for data-backed Popular on Pulse.
reel_anchor = '        "content": row.get("caption") or "",\n'
if '"hashtags": row.get("hashtags") or "",' not in route_src:
    if route_src.count(reel_anchor) != 1:
        raise SystemExit("Could not find the expected Reel item mapping; backups created, no files changed.")
    route_src = route_src.replace(reel_anchor, reel_anchor + '        "hashtags": row.get("hashtags") or "",\n', 1)

# Fetch suggested creators from actual users with public media, excluding the signed-in
# user and accounts already followed. This reuses current schema only.
suggest_anchor = '''        posts = _load_posts(conn, current_user, mode)
        reels = _load_reels(conn, current_user, mode)
'''
suggest_replacement = '''        posts = _load_posts(conn, current_user, mode)
        reels = _load_reels(conn, current_user, mode)
        creator_rows = conn.execute("""
            SELECT u.username, COALESCE(NULLIF(u.name, ''), u.username) AS name,
                   u.profile_pic
            FROM users u
            WHERE u.username <> %s
              AND COALESCE(u.hidden, 0) = 0
              AND COALESCE(u.banned, 0) = 0
              AND COALESCE(u.deleted, 0) = 0
              AND NOT EXISTS (
                  SELECT 1 FROM user_follows f
                  WHERE f.follower_username = %s
                    AND f.followed_username = u.username
              )
              AND (
                  EXISTS (
                      SELECT 1 FROM posts p
                      WHERE p.username = u.username
                        AND (NULLIF(p.image, '') IS NOT NULL
                             OR NULLIF(p.video, '') IS NOT NULL
                             OR NULLIF(p.thumbnail, '') IS NOT NULL)
                        AND (p.expires_at IS NULL OR p.expires_at > %s)
                  )
                  OR EXISTS (
                      SELECT 1 FROM reels r
                      WHERE r.user_id = u.id
                        AND r.visibility = 'public'
                        AND r.deleted IS NOT TRUE
                  )
              )
            ORDER BY
              (SELECT COUNT(*) FROM posts p
               WHERE p.username = u.username
                 AND p.created_at >= NOW() - INTERVAL '30 days') DESC,
              (SELECT COUNT(*) FROM reels r
               WHERE r.user_id = u.id AND r.deleted IS NOT TRUE
                 AND r.visibility = 'public') DESC,
              u.username
            LIMIT 8
        """, (current_user, current_user, datetime.now().isoformat())).fetchall()
'''
if "creator_rows = conn.execute" not in route_src:
    if route_src.count(suggest_anchor) != 1:
        raise SystemExit("Could not find the expected data loading block; backups created, no files changed.")
    route_src = route_src.replace(suggest_anchor, suggest_replacement, 1)

# Build data-backed popular topics from real hashtags in the current result sample.
items_anchor = "    items = items[:72]"
items_replacement = '''
    topic_counts = Counter()
    for item in items:
        topic_source = f"{item.get('content', '')} {item.get('hashtags', '')}"
        tags = {tag.lower() for tag in re.findall(r"(?<!\\w)#([A-Za-z0-9_]+)", topic_source)}
        for tag in tags:
            topic_counts[tag] += 1
    popular_topics = [
        {"tag": tag, "count": count}
        for tag, count in topic_counts.most_common(5)
    ]

    creator_suggestions = []
    suggestion_seen = set()
    for creator in creator_rows:
        username = creator["username"]
        if username in suggestion_seen:
            continue
        suggestion_seen.add(username)
        creator_suggestions.append({
            "username": username,
            "name": creator["name"],
            "profile_pic": creator["profile_pic"],
            "is_following": username in followed,
        })
'''
if "topic_counts = Counter()" not in route_src:
    item_idx = route_src.find(items_anchor)
    loop_idx = route_src.find("    for item in items:", item_idx + len(items_anchor)) if item_idx >= 0 else -1
    if item_idx < 0 or loop_idx < 0:
        raise SystemExit("Could not find the items ordering loop; backups created, no files changed.")
    route_src = route_src[:loop_idx] + items_replacement + "\n" + route_src[loop_idx:]

render_anchor = '''        items=items,
        followed_count=len(followed),
    )
'''
render_replacement = '''        items=items,
        followed_count=len(followed),
        popular_topics=popular_topics,
        creator_suggestions=creator_suggestions,
    )
'''
if "popular_topics=popular_topics" not in route_src:
    if route_src.count(render_anchor) != 1:
        raise SystemExit("Could not find the expected template context block; backups created, no files changed.")
    route_src = route_src.replace(render_anchor, render_replacement, 1)

# Premium Pulse page: no dashboard greeting, no old right panel, no Pulse Signal block.
template = r'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="csrf-token" content="{{ csrf_token() }}">
    <title>{{ title }} · Lionex</title>
    <link rel="stylesheet" href="{{ url_for('static', filename='css/dashboard.css') }}">
    <link rel="stylesheet" href="{{ url_for('static', filename='css/mobile.css') }}">
    <link rel="stylesheet" href="{{ url_for('static', filename='css/call.css') }}">
    <link rel="stylesheet" href="{{ url_for('static', filename='css/mobile_social_final.css') }}">
    <link rel="stylesheet" href="{{ url_for('static', filename='css/pulse.css') }}">
    <script src="https://unpkg.com/lucide@latest"></script>
</head>
<body class="pulse-page" data-current-user="{{ user|e }}">
    {% include "components/sidebar.html" %}

    <div class="pulse-shell">
        <main class="pulse-main">
            <header class="pulse-heading">
                <div class="pulse-heading-copy">
                    <div class="pulse-kicker">LIONEX <span>/</span> DISCOVER</div>
                    <h1>Pulse<span class="pulse-orb" aria-hidden="true"></span></h1>
                    <p>Discover what’s happening across Lionex.</p>
                </div>
                <label class="pulse-search" aria-label="Search Pulse content">
                    <i data-lucide="search" aria-hidden="true"></i>
                    <input id="pulseSearch" type="search" placeholder="Search creators, topics, or ideas..." autocomplete="off">
                    <kbd>⌘ K</kbd>
                </label>
            </header>

            <nav class="pulse-categories" aria-label="Explore categories">
                <button type="button" class="pulse-category active" data-filter="all">For You</button>
                <button type="button" class="pulse-category" data-filter="reels">Reels</button>
                <button type="button" class="pulse-category" data-filter="design">Design</button>
                <button type="button" class="pulse-category" data-filter="technology">Technology</button>
                <button type="button" class="pulse-category" data-filter="ai">AI Creations</button>
                <button type="button" class="pulse-category" data-filter="lifestyle">Lifestyle</button>
                <button type="button" class="pulse-category" data-filter="gaming">Gaming</button>
            </nav>

            {% if items %}
            <section class="pulse-grid" aria-label="{{ title }} media">
                {% for item in items %}
                <article class="pulse-card"
                         data-kind="{{ item.kind }}"
                         data-search="{{ (item.creator_name ~ ' ' ~ item.creator_username ~ ' ' ~ item.content ~ ' ' ~ item.get('hashtags', ''))|lower|e }}">
                    <a class="pulse-media {% if not item.preview_url %}pulse-media-no-image{% endif %}"
                       href="{{ item.url }}"
                       aria-label="Open {{ item.kind }} by @{{ item.creator_username }}">
                        {% if item.preview_url %}
                        <img src="{{ item.preview_url }}" alt="{{ item.content[:110] }}" loading="lazy">
                        {% else %}
                        <div class="pulse-fallback-art" aria-hidden="true"><span>{{ 'REEL' if item.is_video else 'PULSE' }}</span></div>
                        {% endif %}
                        <span class="pulse-type"><i data-lucide="{{ 'play' if item.is_video else 'image' }}"></i>{{ 'REEL' if item.is_video else 'POST' }}</span>
                        {% if item.is_video %}<span class="pulse-play" aria-hidden="true"><i data-lucide="play"></i></span>{% endif %}
                        <div class="pulse-media-shade"></div>
                        <div class="pulse-media-caption">
                            {% if loop.index == 1 %}<span class="pulse-feature-eyebrow">FEATURED DISCOVERY</span>{% endif %}
                            {% if item.content %}<strong>{{ item.content[:100] }}</strong>{% else %}<strong>Worth discovering.</strong>{% endif %}
                            {% if loop.index == 1 %}<span class="pulse-feature-subtitle">Ideas, people, and perspectives from across Lionex.</span>{% endif %}
                        </div>
                        <div class="pulse-media-metrics">
                            <span><i data-lucide="heart"></i>{{ item.like_count }}</span>
                            <span><i data-lucide="eye"></i>{{ item.total_views }}</span>
                            {% if mode == 'trending' and item.recent_views %}<span class="pulse-growth">+{{ item.recent_views }} / 24h</span>{% endif %}
                        </div>
                    </a>
                    <div class="pulse-card-footer">
                        <a class="pulse-creator-avatar" href="{{ url_for('profile', username=item.creator_username) }}" aria-label="View @{{ item.creator_username }}">
                            {% if item.creator_profile_pic %}
                            <img src="{{ url_for('serve_profile_photo', username=item.creator_username) }}" alt="" loading="lazy">
                            {% else %}<span>{{ (item.creator_name or 'L')[0]|upper }}</span>{% endif %}
                        </a>
                        <div class="pulse-creator-meta">
                            <a href="{{ url_for('profile', username=item.creator_username) }}" class="pulse-creator-name">{{ item.creator_name }}</a>
                            <span>@{{ item.creator_username }}</span>
                        </div>
                        {% if item.creator_username and item.creator_username != user %}
                        <button class="pulse-follow-btn"
                                type="button"
                                data-follow-url="{{ url_for('pulse.follow_user', username=item.creator_username) }}"
                                data-following="{{ 'true' if item.is_following else 'false' }}">
                            {{ 'Following' if item.is_following else '+ Follow' }}
                        </button>
                        {% endif %}
                    </div>
                    {% if item.followed_liker %}
                    <div class="pulse-liked-by"><i data-lucide="heart"></i> Liked by <strong>@{{ item.followed_liker }}</strong> you follow</div>
                    {% endif %}
                </article>
                {% endfor %}
            </section>
            <div class="pulse-no-results" id="pulseNoResults" hidden>No matches in this discovery feed.</div>
            {% else %}
            <section class="pulse-empty">
                <span class="pulse-empty-icon"><i data-lucide="compass"></i></span>
                {% if mode == 'following' %}
                <h2>Your Following feed is waiting</h2>
                <p>Follow creators. Their liked posts and Reels will appear here.</p>
                <a href="/feed">Discover creators <i data-lucide="arrow-up-right"></i></a>
                {% elif mode == 'trending' %}
                <h2>Trends need real activity</h2>
                <p>As people view and engage with public posts and Reels, the leaderboard will reflect recorded activity.</p>
                {% else %}
                <h2>Find your next obsession.</h2>
                <p>Public posts and Reels will appear here as creators share their work.</p>
                {% endif %}
            </section>
            {% endif %}
        </main>

        <aside class="pulse-right" aria-label="Explore sidebar">
            <section class="pulse-panel popular-panel">
                <header class="pulse-panel-heading"><h2>Popular on Pulse</h2><span>From real content</span></header>
                {% if popular_topics %}
                <ol class="pulse-topic-list">
                    {% for topic in popular_topics %}
                    <li>
                        <span class="pulse-topic-rank">{{ loop.index }}</span>
                        <span class="pulse-topic-art art-{{ loop.index }}"><i data-lucide="{{ ['sparkles','cpu','palette','atom','camera'][loop.index0] }}"></i></span>
                        <div class="pulse-topic-copy"><strong>#{{ topic.tag }}</strong><span>{{ topic.count }} matching posts/Reels in this feed</span></div>
                        <i class="pulse-topic-arrow" data-lucide="chevron-right"></i>
                    </li>
                    {% endfor %}
                </ol>
                {% else %}
                <div class="pulse-panel-empty"><i data-lucide="hash"></i><p>Hashtags will surface here as creators add them to posts and Reels.</p></div>
                {% endif %}
            </section>

            <section class="pulse-panel creators-panel">
                <header class="pulse-panel-heading"><h2>Creators to discover</h2><span>{{ creator_suggestions|length }} creators</span></header>
                {% if creator_suggestions %}
                <div class="pulse-creator-list">
                    {% for creator in creator_suggestions %}
                    <div class="pulse-suggested-creator">
                        <a href="{{ url_for('profile', username=creator.username) }}" class="pulse-suggested-avatar">
                            {% if creator.profile_pic %}
                            <img src="{{ url_for('serve_profile_photo', username=creator.username) }}" alt="" loading="lazy">
                            {% else %}<span>{{ (creator.name or 'L')[0]|upper }}</span>{% endif %}
                        </a>
                        <div class="pulse-suggested-meta">
                            <a href="{{ url_for('profile', username=creator.username) }}">{{ creator.name }}</a>
                            <span>@{{ creator.username }}</span>
                        </div>
                        <button class="pulse-follow-btn" type="button"
                                data-follow-url="{{ url_for('pulse.follow_user', username=creator.username) }}"
                                data-following="{{ 'true' if creator.is_following else 'false' }}">
                            {{ 'Following' if creator.is_following else '+ Follow' }}
                        </button>
                    </div>
                    {% endfor %}
                </div>
                {% else %}
                <div class="pulse-panel-empty"><i data-lucide="users"></i><p>New creators with public content will show up here.</p></div>
                {% endif %}
            </section>
        </aside>
    </div>

    {% include "components/mobile_nav.html" %}

    <script>
    document.addEventListener("DOMContentLoaded", () => {
        if (window.lucide) window.lucide.createIcons();
        const search = document.getElementById("pulseSearch");
        const cards = [...document.querySelectorAll(".pulse-card")];
        const categoryButtons = [...document.querySelectorAll(".pulse-category")];
        const noResults = document.getElementById("pulseNoResults");
        let activeFilter = "all";
        const categoryRules = {
            reels: (card) => card.dataset.kind === "reel",
            design: (card) => /design|art|architect|creative|fashion|photo|visual/.test(card.dataset.search),
            technology: (card) => /tech|code|gpu|computer|ai model|software|robot|digital/.test(card.dataset.search),
            ai: (card) => /\bai\b|artificial intelligence|generation|prompt|model/.test(card.dataset.search),
            lifestyle: (card) => /travel|food|fitness|life|health|nature|home|style/.test(card.dataset.search),
            gaming: (card) => /game|gaming|gamer|playstation|xbox|steam|esport/.test(card.dataset.search)
        };
        const applyFilters = () => {
            const query = (search?.value || "").trim().toLowerCase();
            let shown = 0;
            cards.forEach((card) => {
                const matchesQuery = !query || card.dataset.search.includes(query);
                const matcher = categoryRules[activeFilter];
                const matchesCategory = !matcher || matcher(card);
                const visible = matchesQuery && matchesCategory;
                card.hidden = !visible;
                if (visible) shown += 1;
            });
            if (noResults) noResults.hidden = shown !== 0;
        };
        search?.addEventListener("input", applyFilters);
        categoryButtons.forEach((button) => {
            button.addEventListener("click", () => {
                activeFilter = button.dataset.filter || "all";
                categoryButtons.forEach((other) => {
                    const active = other === button;
                    other.classList.toggle("active", active);
                    other.setAttribute("aria-pressed", active ? "true" : "false");
                });
                applyFilters();
            });
        });
        document.querySelectorAll(".pulse-follow-btn").forEach((button) => {
            button.addEventListener("click", async () => {
                const wasFollowing = button.dataset.following === "true";
                const oldText = button.textContent;
                button.disabled = true;
                button.textContent = "Saving…";
                try {
                    const response = await fetch(button.dataset.followUrl, {
                        method: "POST",
                        credentials: "same-origin",
                        headers: {
                            "Content-Type": "application/json",
                            "X-CSRFToken": document.querySelector('meta[name="csrf-token"]')?.content || ""
                        },
                        body: JSON.stringify({ action: wasFollowing ? "unfollow" : "follow" })
                    });
                    const result = await response.json();
                    if (!response.ok || !result.success) throw new Error(result.error || "Follow action failed");
                    button.dataset.following = result.following ? "true" : "false";
                    button.textContent = result.following ? "Following" : "+ Follow";
                } catch (error) {
                    console.error("Pulse follow action failed:", error);
                    button.textContent = oldText.trim() || "Retry";
                } finally {
                    button.disabled = false;
                }
            });
        });
        document.addEventListener("keydown", (event) => {
            if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
                event.preventDefault(); search?.focus();
            }
            if (event.key === "Escape" && document.activeElement === search) {
                search.value = ""; applyFilters(); search.blur();
            }
        });
    });
    </script>
</body>
</html>
'''

css = r'''/* Lionex Pulse — page-scoped premium discovery design */
.pulse-page {
    --pulse-bg: #050609;
    --pulse-surface: rgba(12, 14, 20, .94);
    --pulse-line: rgba(153, 161, 183, .19);
    --pulse-muted: #9299ad;
    --pulse-text: #f7f8fc;
    --pulse-purple: #a855f7;
    --pulse-purple-light: #c084fc;
    margin: 0 !important;
    min-height: 100vh;
    background:
        radial-gradient(ellipse at 35% -10%, rgba(100, 40, 160, .15), transparent 38%),
        radial-gradient(ellipse at 95% 0%, rgba(62, 74, 130, .10), transparent 27%),
        var(--pulse-bg) !important;
    color: var(--pulse-text);
    display: block !important;
    overflow-x: hidden;
}
.pulse-page *, .pulse-page *::before, .pulse-page *::after { box-sizing: border-box; }
.pulse-page a { color: inherit; }

/* Compact icon-only left rail; the shared sidebar stays unchanged elsewhere. */
.pulse-page > .sidebar {
    position: fixed !important;
    inset: 0 auto 0 0 !important;
    width: 78px !important;
    min-width: 78px !important;
    max-width: 78px !important;
    height: 100vh !important;
    padding: 0 !important;
    margin: 0 !important;
    z-index: 1000;
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    overflow: visible !important;
    background: rgba(8, 10, 14, .97) !important;
    border-right: 1px solid rgba(173, 180, 203, .16) !important;
    box-shadow: 9px 0 35px rgba(0, 0, 0, .16);
}
.pulse-page .sidebar .logo-section {
    flex: 0 0 90px;
    width: 100%;
    height: 90px !important;
    display: grid !important;
    place-items: center !important;
    border: 0 !important;
    padding: 0 !important;
    margin: 0 !important;
}
.pulse-page .sidebar .sidebar-logo { display: none !important; }
.pulse-page .sidebar .logo-section::after {
    content: "L";
    display: grid;
    place-items: center;
    width: 34px;
    height: 40px;
    color: #f9f7ff;
    font-size: 31px;
    line-height: 1;
    font-weight: 800;
    letter-spacing: -.08em;
    text-shadow: 0 0 24px rgba(192, 132, 252, .16);
}
.pulse-page .sidebar nav {
    width: 100% !important;
    flex: 1 1 auto;
    display: block !important;
    padding: 8px 8px 0 !important;
    margin: 0 !important;
}
.pulse-page .sidebar nav ul {
    width: 100% !important;
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    gap: 10px !important;
    padding: 0 !important;
    margin: 0 !important;
    list-style: none !important;
}
.pulse-page .sidebar nav ul li {
    display: block !important;
    width: 58px !important;
    min-width: 58px !important;
    height: 52px !important;
    min-height: 52px !important;
    padding: 0 !important;
    margin: 0 !important;
    border: 0 !important;
}
.pulse-page .sidebar nav ul li a {
    position: relative;
    width: 58px !important;
    height: 52px !important;
    padding: 0 !important;
    margin: 0 !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 0 !important;
    color: #d5d8e2 !important;
    background: transparent !important;
    border: 1px solid transparent !important;
    border-radius: 17px !important;
    box-shadow: none !important;
    text-decoration: none !important;
    transition: background .18s ease, border-color .18s ease, color .18s ease, box-shadow .18s ease;
}
.pulse-page .sidebar nav ul li a span { display: none !important; }
.pulse-page .sidebar nav ul li a i,
.pulse-page .sidebar nav ul li a svg {
    width: 24px !important;
    height: 24px !important;
    margin: 0 !important;
    color: currentColor !important;
    stroke: currentColor !important;
}
.pulse-page .sidebar nav ul li a:hover {
    color: #fff !important;
    background: rgba(255, 255, 255, .055) !important;
    border-color: rgba(255, 255, 255, .08) !important;
}
.pulse-page .sidebar nav ul li.active a,
.pulse-page .sidebar nav ul li a[aria-current="page"] {
    color: #fff !important;
    background: linear-gradient(140deg, rgba(147, 51, 234, .24), rgba(70, 35, 112, .17)) !important;
    border: 1px solid rgba(192, 132, 252, .95) !important;
    box-shadow: 0 0 0 1px rgba(168, 85, 247, .13), 0 0 22px rgba(147, 51, 234, .20), inset 0 0 18px rgba(168, 85, 247, .06) !important;
}
.pulse-page .sidebar nav ul li.active a::before,
.pulse-page .sidebar nav ul li.active a::after { display: none !important; }
.pulse-page .sidebar-footer {
    flex: 0 0 auto;
    width: 100% !important;
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    padding: 12px 0 17px !important;
    margin: 0 !important;
    background: transparent !important;
    border: 0 !important;
}
.pulse-page .sidebar-user-card {
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    width: 52px !important;
    min-width: 52px !important;
    height: 52px !important;
    min-height: 52px !important;
    padding: 0 !important;
    margin: 0 auto 12px !important;
    border-radius: 50% !important;
    border: 1px solid rgba(255, 255, 255, .16) !important;
    background: #14161c !important;
    overflow: hidden !important;
}
.pulse-page .sidebar-user-info,
.pulse-page .sidebar-user-menu,
.pulse-page .sidebar-menu-btn,
.pulse-page .sidebar-logout-form { display: none !important; }
.pulse-page .sidebar-user-left { display: flex !important; justify-content: center !important; width: 100% !important; margin: 0 !important; }
.pulse-page .sidebar-user-avatar { width: 44px !important; height: 44px !important; flex: 0 0 44px !important; margin: 0 !important; }

/* Main two-column shell: content grid plus the two requested discovery panels. */
.pulse-shell {
    width: calc(100% - 78px);
    min-height: 100vh;
    margin: 0 0 0 78px;
    padding: 27px 28px 42px 30px;
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(280px, 326px);
    align-items: start;
    gap: 25px;
}
.pulse-main { min-width: 0; width: 100%; }
.pulse-heading {
    display: grid;
    grid-template-columns: minmax(245px, .85fr) minmax(260px, 1.15fr);
    align-items: center;
    gap: 24px;
    margin: 3px 0 22px;
}
.pulse-kicker {
    margin-bottom: 9px;
    color: #b2a2fa;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: .22em;
}
.pulse-kicker span { color: #666d80; padding: 0 5px; }
.pulse-heading h1 {
    display: flex;
    align-items: center;
    gap: 11px;
    margin: 0;
    font-size: clamp(48px, 5.2vw, 72px);
    font-weight: 820;
    letter-spacing: -.065em;
    line-height: .98;
    color: #f9f9fd;
}
.pulse-orb {
    display: inline-block;
    width: 11px;
    height: 11px;
    border-radius: 50%;
    background: #bf75ff;
    box-shadow: 0 0 9px #b05cff, 0 0 22px rgba(168, 85, 247, .9), 0 0 38px rgba(168, 85, 247, .3);
    transform: translateY(2px);
}
.pulse-heading-copy > p {
    margin: 8px 0 0;
    color: #9ca4bb;
    font-size: 15px;
    letter-spacing: -.01em;
}
.pulse-search {
    min-width: 0;
    height: 54px;
    border-radius: 30px;
    border: 1px solid rgba(161, 169, 195, .36);
    background: linear-gradient(135deg, rgba(22, 24, 33, .94), rgba(14, 15, 22, .96));
    padding: 0 17px;
    display: flex;
    align-items: center;
    gap: 12px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, .035), 0 8px 28px rgba(0, 0, 0, .10);
}
.pulse-search > svg { width: 21px; height: 21px; flex: 0 0 21px; color: #eff0fa; }
.pulse-search input {
    width: 100%;
    min-width: 0;
    outline: 0;
    border: 0;
    background: transparent;
    color: #f8f8fb;
    font: inherit;
    font-size: 13px;
}
.pulse-search input::placeholder { color: #8c93a7; }
.pulse-search kbd { flex: 0 0 auto; color: #686f81; font: 10px ui-monospace, monospace; border: 1px solid #343746; border-radius: 5px; padding: 4px 5px; }
.pulse-categories {
    display: flex;
    gap: 9px;
    align-items: center;
    overflow-x: auto;
    padding: 0 1px 15px;
    margin: 0 0 4px;
    scrollbar-width: none;
}
.pulse-categories::-webkit-scrollbar { display: none; }
.pulse-category {
    flex: 0 0 auto;
    min-height: 39px;
    padding: 0 21px;
    border-radius: 24px;
    border: 1px solid rgba(145, 153, 176, .23);
    background: linear-gradient(180deg, rgba(19, 21, 29, .9), rgba(12, 13, 18, .92));
    color: #d5d7e2;
    font: inherit;
    font-size: 12px;
    cursor: pointer;
    transition: .18s ease;
}
.pulse-category:hover { border-color: rgba(192, 132, 252, .55); color: #fff; }
.pulse-category.active {
    border-color: #c084fc;
    color: #fff;
    background: linear-gradient(120deg, rgba(126, 34, 206, .46), rgba(76, 29, 149, .27));
    box-shadow: 0 0 0 1px rgba(192, 132, 252, .16), 0 0 18px rgba(147, 51, 234, .19), inset 0 0 14px rgba(192, 132, 252, .07);
}

/* Editorial discovery grid: one featured post, one reel, then smaller tiles. */
.pulse-grid {
    display: grid;
    grid-template-columns: repeat(12, minmax(0, 1fr));
    gap: 13px;
    align-items: stretch;
}
.pulse-card {
    position: relative;
    min-width: 0;
    grid-column: span 3;
    overflow: hidden;
    border: 1px solid rgba(150, 160, 186, .24);
    border-radius: 15px;
    background: linear-gradient(160deg, rgba(17, 19, 28, .98), rgba(7, 8, 12, .99));
    box-shadow: 0 11px 30px rgba(0, 0, 0, .20);
    transition: border-color .2s ease, transform .2s ease, box-shadow .2s ease;
}
.pulse-card[hidden] { display: none !important; }
.pulse-card:hover { transform: translateY(-2px); border-color: rgba(192, 132, 252, .50); box-shadow: 0 16px 35px rgba(0, 0, 0, .28); }
.pulse-card:nth-child(1) { grid-column: span 7; }
.pulse-card:nth-child(2) { grid-column: span 5; }
.pulse-media {
    position: relative;
    display: block;
    height: 250px;
    min-height: 250px;
    overflow: hidden;
    background: #12141e;
    color: #fff;
    text-decoration: none;
    isolation: isolate;
}
.pulse-card:nth-child(1) .pulse-media,
.pulse-card:nth-child(2) .pulse-media { height: 360px; min-height: 360px; }
.pulse-media > img {
    display: block;
    position: absolute;
    inset: 0;
    z-index: -2;
    width: 100%;
    height: 100%;
    object-fit: cover;
    transition: transform .45s cubic-bezier(.2,.7,.2,1), filter .25s ease;
}
.pulse-card:hover .pulse-media > img { transform: scale(1.035); filter: saturate(1.06); }
.pulse-fallback-art {
    position: absolute;
    inset: 0;
    z-index: -2;
    display: grid;
    place-items: center;
    background: radial-gradient(circle at 65% 35%, rgba(147, 51, 234, .34), transparent 32%), linear-gradient(145deg, #222033, #10131b 58%, #090a0e);
}
.pulse-fallback-art span { color: rgba(235, 224, 255, .48); font-size: 30px; font-weight: 850; letter-spacing: .22em; }
.pulse-media-shade { position: absolute; inset: 0; z-index: -1; background: linear-gradient(180deg, rgba(2, 3, 8, .25) 0%, transparent 26%, transparent 43%, rgba(2, 3, 7, .84) 100%); }
.pulse-type {
    position: absolute;
    top: 12px;
    left: 12px;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 7px 10px;
    border: 1px solid rgba(255, 255, 255, .13);
    border-radius: 8px;
    color: white;
    background: rgba(5, 7, 12, .69);
    backdrop-filter: blur(10px);
    font-size: 9px;
    font-weight: 800;
    letter-spacing: .1em;
}
.pulse-type svg { width: 12px; height: 12px; }
.pulse-play {
    position: absolute;
    top: 50%; left: 50%;
    display: grid;
    place-items: center;
    width: 52px; height: 52px;
    transform: translate(-50%, -50%);
    border-radius: 50%;
    border: 1px solid rgba(255,255,255,.58);
    color: #fff;
    background: rgba(5, 6, 10, .54);
    box-shadow: 0 0 24px rgba(0, 0, 0, .2);
    backdrop-filter: blur(8px);
}
.pulse-play svg { width: 21px; height: 21px; fill: currentColor; }
.pulse-media-caption { position: absolute; left: 16px; right: 16px; bottom: 53px; display: flex; flex-direction: column; gap: 4px; }
.pulse-media-caption strong { display: -webkit-box; overflow: hidden; color: #fff; font-size: 18px; font-weight: 780; line-height: 1.23; letter-spacing: -.025em; text-shadow: 0 2px 14px rgba(0,0,0,.45); -webkit-box-orient: vertical; -webkit-line-clamp: 2; }
.pulse-card:nth-child(1) .pulse-media-caption strong { font-size: clamp(19px, 1.7vw, 25px); }
.pulse-feature-eyebrow { color: #d5b7ff; font-size: 9px; font-weight: 850; letter-spacing: .16em; }
.pulse-feature-subtitle { color: rgba(248, 248, 255, .84); font-size: 12px; line-height: 1.35; }
.pulse-media-metrics { position: absolute; left: 15px; right: 15px; bottom: 13px; display: flex; align-items: center; gap: 15px; color: rgba(255,255,255,.96); font-size: 10px; font-weight: 650; }
.pulse-media-metrics span { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; }
.pulse-media-metrics svg { width: 15px; height: 15px; }
.pulse-growth { margin-left: auto; color: #d8b4fe; font-weight: 750; }
.pulse-card-footer { display: flex; align-items: center; gap: 8px; min-width: 0; padding: 11px 12px 12px; border-top: 1px solid rgba(255,255,255,.045); background: rgba(9, 10, 15, .93); }
.pulse-creator-avatar, .pulse-suggested-avatar { flex: 0 0 auto; display: grid; place-items: center; width: 31px; height: 31px; overflow: hidden; border-radius: 50%; color: white; background: linear-gradient(145deg, #38304a, #12141b); border: 1px solid rgba(255,255,255,.18); text-decoration: none; font-size: 11px; font-weight: 750; }
.pulse-creator-avatar img, .pulse-suggested-avatar img { display: block; width: 100%; height: 100%; object-fit: cover; }
.pulse-creator-meta, .pulse-suggested-meta { display: flex; flex-direction: column; gap: 3px; min-width: 0; flex: 1 1 auto; }
.pulse-creator-name, .pulse-suggested-meta > a { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: #f5f4fb; font-size: 10px; font-weight: 750; text-decoration: none; }
.pulse-creator-meta > span, .pulse-suggested-meta > span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: #858da2; font-size: 9px; }
.pulse-follow-btn {
    flex: 0 0 auto;
    padding: 7px 9px;
    border: 1px solid rgba(146, 154, 179, .38);
    border-radius: 9px;
    background: rgba(19, 21, 29, .9);
    color: #ececf5;
    font: inherit;
    font-size: 9px;
    font-weight: 750;
    cursor: pointer;
    white-space: nowrap;
    transition: .18s ease;
}
.pulse-follow-btn:hover { border-color: rgba(192,132,252,.7); background: rgba(126,34,206,.20); }
.pulse-follow-btn[data-following="true"] { color: #aeb4c4; background: rgba(255,255,255,.045); }
.pulse-follow-btn:disabled { opacity: .55; cursor: wait; }
.pulse-liked-by { display: flex; align-items: center; gap: 5px; padding: 0 12px 11px; color: #9ca3b6; background: rgba(9,10,15,.93); font-size: 9px; }
.pulse-liked-by svg { width: 12px; height: 12px; color: #d8b4fe; }
.pulse-liked-by strong { color: #dad9e4; }
.pulse-no-results { margin-top: 14px; padding: 38px 20px; text-align: center; border: 1px dashed var(--pulse-line); border-radius: 15px; color: var(--pulse-muted); font-size: 13px; }
.pulse-empty { padding: 65px 20px; margin-top: 18px; text-align: center; border: 1px solid var(--pulse-line); border-radius: 17px; background: linear-gradient(160deg, rgba(18,20,29,.85), rgba(9,10,15,.85)); }
.pulse-empty-icon { display: inline-grid; place-items: center; width: 56px; height: 56px; border-radius: 18px; background: rgba(147,51,234,.14); border: 1px solid rgba(192,132,252,.23); color: #d8b4fe; }
.pulse-empty-icon svg { width: 26px; height: 26px; }
.pulse-empty h2 { margin: 16px 0 7px; color: #f5f4fb; font-size: 20px; }
.pulse-empty p { max-width: 410px; margin: 0 auto; color: var(--pulse-muted); font-size: 12px; line-height: 1.65; }
.pulse-empty > a { display: inline-flex; align-items: center; gap: 6px; margin-top: 18px; padding: 10px 13px; border-radius: 9px; background: #f5f3fc; color: #111217; text-decoration: none; font-size: 11px; font-weight: 800; }
.pulse-empty > a svg { width: 13px; height: 13px; }

/* Right rail: exactly two panels, no Pulse Signal section. */
.pulse-right { position: sticky; top: 24px; display: flex; flex-direction: column; gap: 15px; min-width: 0; }
.pulse-panel { min-width: 0; border: 1px solid rgba(139, 149, 174, .22); border-radius: 17px; background: linear-gradient(148deg, rgba(13,15,21,.96), rgba(7,8,12,.96)); box-shadow: 0 12px 32px rgba(0,0,0,.15); overflow: hidden; }
.pulse-panel-heading { min-height: 57px; padding: 17px 18px 13px; display: flex; align-items: center; justify-content: space-between; gap: 10px; border-bottom: 1px solid rgba(255,255,255,.07); }
.pulse-panel-heading h2 { min-width: 0; margin: 0; color: #f4f4fa; font-size: 15px; font-weight: 780; letter-spacing: -.025em; }
.pulse-panel-heading > span { flex: 0 0 auto; color: #858da2; font-size: 9px; }
.pulse-topic-list { list-style: none; margin: 0; padding: 0 17px; }
.pulse-topic-list li { display: grid; grid-template-columns: 20px 48px minmax(0,1fr) 14px; align-items: center; gap: 10px; min-height: 76px; padding: 10px 0; border-bottom: 1px solid rgba(255,255,255,.07); }
.pulse-topic-list li:last-child { border-bottom: 0; }
.pulse-topic-rank { color: #7e879d; font-size: 12px; font-weight: 750; text-align: center; }
.pulse-topic-art { display: grid; place-items: center; width: 48px; height: 48px; border: 1px solid rgba(255,255,255,.13); border-radius: 11px; background: radial-gradient(circle at 40% 30%, rgba(147,51,234,.38), transparent 58%), #171923; color: #d8b4fe; }
.pulse-topic-art svg { width: 22px; height: 22px; }
.pulse-topic-art.art-2 { color: #c4d7ff; background: linear-gradient(145deg,#333f50,#11151d); }
.pulse-topic-art.art-3 { color: #d2d9ee; background: linear-gradient(145deg,#47515b,#151820); }
.pulse-topic-copy { display: flex; flex-direction: column; gap: 5px; min-width: 0; }
.pulse-topic-copy strong { overflow-wrap: anywhere; color: #f1f1f8; font-size: 11px; font-weight: 800; }
.pulse-topic-copy span { color: #8890a4; font-size: 9px; line-height: 1.35; }
.pulse-topic-arrow { width: 14px; height: 14px; color: #7e8798; }
.pulse-panel-empty { display: flex; align-items: flex-start; gap: 10px; padding: 20px 18px 22px; color: #8f96aa; }
.pulse-panel-empty > svg { flex: 0 0 18px; width: 18px; height: 18px; color: #bd83fb; }
.pulse-panel-empty p { margin: 0; font-size: 11px; line-height: 1.6; }
.pulse-creator-list { padding: 4px 15px 9px; }
.pulse-suggested-creator { display: flex; align-items: center; gap: 9px; padding: 10px 0; min-width: 0; }
.pulse-suggested-avatar { width: 39px; height: 39px; }
.pulse-suggested-meta > a { font-size: 11px; }
.pulse-suggested-meta > span { font-size: 9px; }
.pulse-right .pulse-follow-btn { min-width: 78px; text-align: center; padding: 8px 9px; }

@media (min-width: 1700px) {
    .pulse-shell { padding-left: 36px; padding-right: 34px; grid-template-columns: minmax(0, 1fr) 345px; gap: 28px; }
    .pulse-card:nth-child(1) .pulse-media, .pulse-card:nth-child(2) .pulse-media { height: 400px; min-height: 400px; }
    .pulse-media { height: 280px; min-height: 280px; }
}
@media (max-width: 1280px) {
    .pulse-shell { padding-left: 22px; padding-right: 19px; gap: 18px; grid-template-columns: minmax(0, 1fr) 290px; }
    .pulse-heading { grid-template-columns: minmax(190px, .8fr) minmax(230px, 1.2fr); gap: 16px; }
    .pulse-card:nth-child(1) .pulse-media, .pulse-card:nth-child(2) .pulse-media { height: 315px; min-height: 315px; }
    .pulse-media { height: 220px; min-height: 220px; }
    .pulse-card:nth-child(1) { grid-column: span 7; }
    .pulse-card:nth-child(2) { grid-column: span 5; }
}
@media (max-width: 1080px) {
    .pulse-shell { grid-template-columns: minmax(0, 1fr); padding: 24px 22px 42px; }
    .pulse-right { position: static; display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); align-items: start; }
    .pulse-heading { grid-template-columns: minmax(220px,.8fr) minmax(260px,1.2fr); }
}
@media (max-width: 720px) {
    .pulse-page > .sidebar { display: none !important; }
    .pulse-shell { width: 100%; margin-left: 0; padding: 20px 13px 94px; gap: 20px; }
    .pulse-heading { grid-template-columns: minmax(0,1fr); gap: 15px; margin-bottom: 17px; }
    .pulse-heading h1 { font-size: 52px; }
    .pulse-heading-copy > p { font-size: 13px; }
    .pulse-search { height: 48px; }
    .pulse-search kbd { display: none; }
    .pulse-categories { margin-right: -13px; padding-right: 13px; gap: 7px; }
    .pulse-category { min-height: 36px; padding: 0 15px; font-size: 11px; }
    .pulse-grid { grid-template-columns: repeat(2,minmax(0,1fr)); gap: 9px; }
    .pulse-card, .pulse-card:nth-child(n) { grid-column: span 1; border-radius: 12px; }
    .pulse-card:nth-child(1) { grid-column: span 2; }
    .pulse-card:nth-child(2) { grid-column: span 2; }
    .pulse-card:nth-child(1) .pulse-media { height: 300px; min-height: 300px; }
    .pulse-card:nth-child(2) .pulse-media { height: 265px; min-height: 265px; }
    .pulse-media { height: clamp(155px, 45vw, 240px); min-height: 155px; }
    .pulse-media-caption { left: 11px; right: 11px; bottom: 45px; }
    .pulse-media-caption strong { font-size: 12px; }
    .pulse-card:nth-child(1) .pulse-media-caption strong { font-size: 20px; }
    .pulse-feature-subtitle { font-size: 10px; }
    .pulse-media-metrics { left: 10px; right: 10px; bottom: 10px; gap: 10px; font-size: 9px; }
    .pulse-card-footer { gap: 6px; padding: 9px 8px; }
    .pulse-creator-avatar { width: 27px; height: 27px; }
    .pulse-creator-name { font-size: 9px; }
    .pulse-creator-meta > span { font-size: 8px; }
    .pulse-card-footer .pulse-follow-btn { padding: 6px 7px; font-size: 8px; }
    .pulse-liked-by { padding: 0 8px 9px; }
    .pulse-right { grid-template-columns: minmax(0,1fr); gap: 12px; }
}
@media (max-width: 390px) {
    .pulse-shell { padding-left: 10px; padding-right: 10px; }
    .pulse-card-footer .pulse-follow-btn { display: none; }
    .pulse-card:nth-child(1) .pulse-media { height: 250px; min-height: 250px; }
}
'''

# Write only after all route replacements succeeded.
template_path.parent.mkdir(parents=True, exist_ok=True)
css_path.parent.mkdir(parents=True, exist_ok=True)
pulse_route.write_text(route_src, encoding="utf-8")
template_path.write_text(template, encoding="utf-8")
css_path.write_text(css, encoding="utf-8")

print(f"Pulse UI updated. Backups saved in: {backup_dir}")
print("Updated: routes/pulse.py, templates/pulse.html, static/css/pulse.css")

