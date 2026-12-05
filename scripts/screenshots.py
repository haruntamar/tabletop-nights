"""Take the screenshots of the application: the home page for the README and the seven pages of the
Milestone 3 report section of the plays area.

    python scripts/screenshots.py              # writes docs/assets/app-*.png and docs/milestone3/screenshots/*.png
    python scripts/screenshots.py --html-only  # only the HTML pages, no browser needed

Needs the seeded database (python db/seed.py). It does not need a running server and changes no
data. Every page is rendered through Flask's test client as a logged-in member, saved as HTML, and
photographed by a headless browser. A browser built on Chromium (Chrome, Chromium or Edge) comes first,
because only Chromium draws the squircle corners of the theme (corner-shape in app.css). Firefox works
too and draws ordinary rounded corners. Set BROWSER to the path of the browser if it is not found. The
pages load Bootstrap from the CDN, so the computer must be online.
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app          # noqa: E402
from app.db import query_one        # noqa: E402

OUT = ROOT / "docs" / "milestone3" / "screenshots"
HOME_OUT = ROOT / "docs" / "assets"
STATIC = ROOT / "app" / "static"

# Height of the browser window per picture, so that the whole page is in it.
HEIGHTS = {"app-home-dark": 860, "app-home-light": 860, "app-nights": 700, "app-board": 700, "app-season": 560,
           "app-results": 800, "01-dashboard": 1900, "02-event-plays": 760, "03-record-play-validation": 1500, "04-play-detail": 700,
           "05-most-played": 1150, "06-game-statistics-review-form": 1500, "07-game-statistics-admin": 1500}

# Rows of the sample data that make good pictures. Suspended users cannot log in, so they are skipped.
ACTIVE_PLAYER_SQL = """
SELECT pr.user_id FROM play_results pr JOIN users u ON u.user_id = pr.user_id
WHERE u.is_active AND u.role = 'user'
GROUP BY pr.user_id ORDER BY COUNT(*) DESC, pr.user_id LIMIT 1
"""
BUSY_EVENT_SQL = """
SELECT ps.event_id, e.host_id
FROM play_sessions ps
JOIN events e ON e.event_id = ps.event_id
JOIN users h  ON h.user_id = e.host_id AND h.is_active
GROUP BY ps.event_id, e.host_id ORDER BY COUNT(*) DESC, ps.event_id LIMIT 1
"""
TWO_PARTICIPANTS_SQL = """
SELECT array_agg(user_id ORDER BY user_id) AS ids
FROM (SELECT user_id FROM event_registrations
      WHERE event_id = %s AND status = 'confirmed' AND attendance IS DISTINCT FROM 'no_show'
      ORDER BY user_id LIMIT 2) x
"""
SCORED_SESSION_SQL = """
SELECT ps.session_id FROM play_sessions ps
WHERE ps.event_id = %s
  AND NOT EXISTS (SELECT 1 FROM play_results pr WHERE pr.session_id = ps.session_id AND pr.score IS NULL)
ORDER BY (SELECT COUNT(*) FROM play_results pr WHERE pr.session_id = ps.session_id) DESC, ps.session_id LIMIT 1
"""
TOP_GAME_SQL = """
SELECT ps.game_id FROM play_sessions ps
JOIN game_reviews gr ON gr.game_id = ps.game_id
GROUP BY ps.game_id ORDER BY COUNT(DISTINCT ps.session_id) DESC, ps.game_id LIMIT 1
"""
PLAYER_WITHOUT_REVIEW_SQL = """
SELECT pr.user_id FROM play_results pr
JOIN play_sessions ps ON ps.session_id = pr.session_id
JOIN users u ON u.user_id = pr.user_id
WHERE ps.game_id = %s AND u.is_active AND u.role = 'user'
  AND NOT EXISTS (SELECT 1 FROM game_reviews gr WHERE gr.user_id = pr.user_id AND gr.game_id = ps.game_id)
ORDER BY pr.user_id LIMIT 1
"""
TWO_PLAYER_GAME_SQL = "SELECT game_id FROM games WHERE min_players <= 2 AND max_players >= 2 ORDER BY game_id LIMIT 1"
ADMIN_SQL = "SELECT user_id FROM users WHERE username = 'admin'"


def standalone(html, theme="dark"):
    """Make a rendered page work as a file: local style and script paths, the final state of every
    animation, and the chosen theme."""
    html = html.replace('"/static/', '"' + STATIC.as_uri() + "/")
    return html.replace('<html lang="en" data-bs-theme="dark">',
                        f'<html lang="en" data-bs-theme="{theme}" data-motion="off">')


def only(html, section):
    """The page with one section of the home page and nothing around it."""
    css = (f"<style>.site-nav,.hero,.site-footer,main>*:not(#{section}){{display:none!important}}"
           f"main.page{{padding:30px 0 34px!important}}#{section}{{padding-top:0!important}}</style></head>")
    return html.replace("</head>", css, 1)


def render_home(app):
    """The home page as a visitor sees it: the first screen in both themes, and four sections alone."""
    html = app.test_client().get("/").get_data(as_text=True)
    dark = standalone(html, "dark")
    return ([("app-home-dark.html", dark), ("app-home-light.html", standalone(html, "light"))]
            + [(f"app-{name}.html", only(dark, name)) for name in ("nights", "board", "season", "results")])


def render_pages(app):
    """Return [(file name, HTML)] for the seven pictures of docs/milestone3/efe.md."""
    with app.app_context():
        player = query_one(ACTIVE_PLAYER_SQL)["user_id"]
        event = query_one(BUSY_EVENT_SQL)
        pair = query_one(TWO_PARTICIPANTS_SQL, (event["event_id"],))["ids"]
        scored = query_one(SCORED_SESSION_SQL, (event["event_id"],))
        session_id = (scored or query_one("SELECT session_id FROM play_sessions WHERE event_id = %s LIMIT 1",
                                          (event["event_id"],)))["session_id"]
        game_id = query_one(TOP_GAME_SQL)["game_id"]
        reviewer = (query_one(PLAYER_WITHOUT_REVIEW_SQL, (game_id,)) or {"user_id": player})["user_id"]
        two_player_game = query_one(TWO_PLAYER_GAME_SQL)["game_id"]
        admin = query_one(ADMIN_SQL)["user_id"]

    def page(user_id, url, post=None):
        client = app.test_client()
        client.post("/dev/login-as", data={"user_id": user_id})
        client.get("/plays/games")          # shows and clears the "logged in" message, so it is not in the picture
        response = client.post(url, data=post) if post is not None else client.get(url)
        if response.status_code != 200:
            raise SystemExit(f"{url} answered {response.status_code} for user {user_id}")
        return standalone(response.get_data(as_text=True))

    a, b = pair
    # A tie without a chosen winner: the form comes back with its message and nothing is saved.
    tie = {"game_id": two_player_game, "duration": "45", "players": [a, b], f"score_{a}": "7", f"score_{b}": "7"}
    host = event["host_id"]
    return [
        ("01-dashboard.html", page(player, "/plays/")),
        ("02-event-plays.html", page(host, f"/plays/events/{event['event_id']}")),
        ("03-record-play-validation.html", page(host, f"/plays/events/{event['event_id']}/new", post=tie)),
        ("04-play-detail.html", page(host, f"/plays/{session_id}")),
        ("05-most-played.html", page(player, "/plays/games")),
        ("06-game-statistics-review-form.html", page(reviewer, f"/plays/games/{game_id}")),
        ("07-game-statistics-admin.html", page(admin, f"/plays/games/{game_id}")),
    ]


def find_browser():
    """Chromium first (it draws the squircle corners), then Firefox."""
    candidates = [os.environ.get("BROWSER"), "google-chrome", "chromium", "chromium-browser", "chrome", "msedge",
                  r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                  r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                  "firefox", r"C:\Program Files\Mozilla Firefox\firefox.exe",
                  "/Applications/Firefox.app/Contents/MacOS/firefox"]
    for c in candidates:
        if c and (shutil.which(c) or Path(c).exists()):
            return shutil.which(c) or c
    return None


def screenshot(browser, html_file, png_file, profile_dir, height=900, width=1280):
    url = html_file.resolve().as_uri()
    if "firefox" in Path(browser).name.lower():
        cmd = [browser, "--headless", "--no-remote", "--profile", str(profile_dir),
               "--window-size", f"{width},{height}", "--screenshot", str(png_file), url]
    else:
        # The virtual time budget lets the web font and Bootstrap arrive before the picture is taken.
        cmd = [browser, "--headless", "--hide-scrollbars", "--force-device-scale-factor=1",
               "--virtual-time-budget=5000", f"--user-data-dir={profile_dir}",
               f"--window-size={width},{height}", f"--screenshot={png_file}", url]
    subprocess.run(cmd, check=True, timeout=120, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--html-only", action="store_true", help="write the HTML pages and stop")
    parser.add_argument("--out", type=Path, default=OUT, help="output folder")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    app = create_app()
    home, pages = render_home(app), render_pages(app)
    HOME_OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        html_dir = args.out if args.html_only else Path(tmp)
        for name, html in home + pages:
            (html_dir / name).write_text(html, encoding="utf-8")
        if args.html_only:
            print(f"Wrote {len(home + pages)} HTML pages to {args.out}")
            return
        browser = find_browser()
        if browser is None:
            raise SystemExit("No browser found. Install Firefox or Chrome, or set BROWSER to its path.")
        for name, _ in home + pages:
            is_home = name.startswith("app-")
            folder = HOME_OUT if is_home else args.out
            png = folder / name.replace(".html", ".png")
            profile = Path(tmp) / "profile"
            shutil.rmtree(profile, ignore_errors=True)
            profile.mkdir()
            screenshot(browser, html_dir / name, png, profile, HEIGHTS.get(png.stem, 900), 1440 if is_home else 1280)
            print("wrote", png.relative_to(ROOT) if png.is_relative_to(ROOT) else png)


if __name__ == "__main__":
    main()
