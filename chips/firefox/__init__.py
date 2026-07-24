"""
Firefox chip — browser automation via swaymsg + wtype + CDP.
Supports focus mode: prompt switches to 'firefox ›', commands route here directly.
"""
import re
import subprocess
import time

NAME        = "firefox"
FOCUSABLE   = True
CAPABILITIES = [
    "firefox_open",
    "firefox_tab_new",
    "firefox_tab_close",
    "firefox_navigate",
    "firefox_back",
    "firefox_forward",
    "firefox_reload",
    "firefox_find",
    "firefox_click",
    "firefox_read",
]

EXAMPLES = [
    '"open firefox" → {"action": "firefox_open", "url": ""}',
    '"open github.com" → {"action": "firefox_open", "url": "https://github.com"}',
    '"go to reddit.com" → {"action": "firefox_navigate", "url": "https://reddit.com"}',
    '"open a new tab" → {"action": "firefox_tab_new"}',
    '"new tab" → {"action": "firefox_tab_new"}',
    '"close tab" → {"action": "firefox_tab_close"}',
    '"close this tab" → {"action": "firefox_tab_close"}',
    '"go back" → {"action": "firefox_back"}',
    '"go forward" → {"action": "firefox_forward"}',
    '"refresh" → {"action": "firefox_reload"}',
    '"reload the page" → {"action": "firefox_reload"}',
    '"find login" → {"action": "firefox_find", "query": "login"}',
    '"search on page for subscribe" → {"action": "firefox_find", "query": "subscribe"}',
    '"click subscribe" → {"action": "firefox_click", "target": "subscribe"}',
    '"read the page" → {"action": "firefox_read"}',
    '"what does this page say" → {"action": "firefox_read"}',
]


# ── wtype keyboard shortcuts ──────────────────────────────────────────────────

def _wtype(*args: str) -> bool:
    """Run wtype with given args. Returns True on success."""
    try:
        result = subprocess.run(["wtype", *args], capture_output=True, timeout=5)
        return result.returncode == 0
    except Exception:
        return False


def _key_combo(mod: str, key: str) -> bool:
    """Send a modifier+key combo via wtype (e.g. ctrl+t)."""
    return _wtype("-M", mod, "-k", key, "-m", mod)


def _focus_firefox() -> bool:
    """Bring Firefox window to focus via swaymsg."""
    try:
        result = subprocess.run(
            ["swaymsg", "[app_id=firefox] focus"],
            capture_output=True, timeout=5,
        )
        if result.returncode == 0:
            time.sleep(0.15)  # let compositor settle
            return True
        # fallback: by title
        result = subprocess.run(
            ["swaymsg", "[title=Firefox] focus"],
            capture_output=True, timeout=5,
        )
        time.sleep(0.15)
        return result.returncode == 0
    except Exception:
        return False


# ── JS injection via address bar ─────────────────────────────────────────────
# Firefox 149+ dropped the Chrome CDP HTTP endpoint. Inject JS by typing
# a javascript: URI into the address bar via wtype — no flags, no extra deps.

def _js_exec(script: str) -> bool:
    """
    Inject a javascript: URI into Firefox's address bar and execute it.
    script must be a single JS expression, no quotes issues assumed by caller.
    Returns True if injection was attempted (no return value available).
    """
    if not _focus_firefox():
        return False
    _key_combo("ctrl", "l")
    time.sleep(0.15)
    _wtype(f"javascript:{script}")
    time.sleep(0.05)
    _wtype("-k", "Return")
    time.sleep(0.3)   # let JS execute before next action
    _wtype("-k", "Escape")  # dismiss address bar if it didn't navigate
    return True


def _js_click(target: str) -> bool:
    """Click element whose text/label/title/value matches target via JS injection."""
    # Escape single quotes in target to avoid breaking the JS string
    safe = target.lower().replace("'", "\\'")
    script = (
        "void(Array.from(document.querySelectorAll("
        "'a,button,input[type=submit],input[type=button],[role=button],[role=link]'"
        f")).find(el=>{{var t=(el.innerText||el.getAttribute('aria-label')"
        f"||el.getAttribute('title')||el.value||'').toLowerCase();"
        f"return t.includes('{safe}');}})?.click())"
    )
    return _js_exec(script)


def _js_read() -> str:
    """Copy page text to clipboard via JS injection, then read with wl-paste."""
    script = "void(navigator.clipboard.writeText(document.body.innerText||document.body.textContent||''))"
    if not _js_exec(script):
        return ""
    time.sleep(0.5)  # let clipboard settle
    try:
        result = subprocess.run(["wl-paste"], capture_output=True, text=True, timeout=5)
        return result.stdout.strip()[:3000]
    except Exception:
        return ""


# ── action implementations ────────────────────────────────────────────────────


def _open(url: str) -> str:
    if not url:
        try:
            subprocess.Popen(
                ["swaymsg", "exec", "firefox"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            return "Opened Firefox."
        except Exception as e:
            return f"Could not open Firefox: {e}"

    try:
        subprocess.Popen(
            ["swaymsg", "exec", f"firefox '{url}'"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        return f"Opened {url}."
    except Exception as e:
        return f"Could not open {url}: {e}"


def _tab_new() -> str:
    if not _focus_firefox():
        return "Firefox window not found."
    _key_combo("ctrl", "t")
    return "Opened new tab."


def _tab_close() -> str:
    if not _focus_firefox():
        return "Firefox window not found."
    _key_combo("ctrl", "w")
    return "Closed tab."


def _navigate(url: str) -> str:
    if not url:
        return "No URL provided."
    if not _focus_firefox():
        # Firefox not open — launch it
        return _open(url)
    # Focus address bar and type URL
    _key_combo("ctrl", "l")
    time.sleep(0.1)
    _wtype(url)
    time.sleep(0.05)
    _wtype("-k", "Return")
    return f"Navigated to {url}."


def _back() -> str:
    if not _focus_firefox():
        return "Firefox window not found."
    _wtype("-M", "alt", "-k", "Left", "-m", "alt")
    return "Went back."


def _forward() -> str:
    if not _focus_firefox():
        return "Firefox window not found."
    _wtype("-M", "alt", "-k", "Right", "-m", "alt")
    return "Went forward."


def _reload() -> str:
    if not _focus_firefox():
        return "Firefox window not found."
    _wtype("-k", "F5")
    return "Reloaded page."


def _find(query: str) -> str:
    if not query:
        return "No search term provided."
    if not _focus_firefox():
        return "Firefox window not found."
    _key_combo("ctrl", "f")
    time.sleep(0.1)
    _wtype(query)
    return f"Searching page for '{query}'."


def _click(target: str) -> str:
    if not target:
        return "No click target specified."
    if _js_click(target):
        return f"Clicked '{target}'."
    return "Firefox window not found."


def _read() -> str:
    text = _js_read()
    if text:
        return f"Page content:\n\n{text}"
    if not _focus_firefox():
        return "Firefox window not found."
    return "Could not read page content."


# ── focus mode fast path ──────────────────────────────────────────────────────

_FAST_PATH = [
    (r"^new tab$",                      lambda m: _tab_new()),
    (r"^close tab$",                    lambda m: _tab_close()),
    (r"^close( this)? tab$",            lambda m: _tab_close()),
    (r"^go back$|^back$",               lambda m: _back()),
    (r"^go forward$|^forward$",         lambda m: _forward()),
    (r"^refresh$|^reload$",             lambda m: _reload()),
    (r"^open (.+)$",                    lambda m: _open(_normalize_url(m.group(1)))),
    (r"^go to (.+)$|^navigate to (.+)$",lambda m: _navigate(_normalize_url(m.group(1) or m.group(2)))),
    (r"^find (.+)$|^search for (.+)$",  lambda m: _find(m.group(1) or m.group(2))),
    (r"^click (.+)$",                   lambda m: _click(m.group(1))),
    (r"^read( page)?$|^what('s| is) on( the)? page$", lambda m: _read()),
]


def _normalize_url(raw: str) -> str:
    raw = raw.strip().strip("'\"")
    if re.match(r"^https?://", raw):
        return raw
    if "." in raw and " " not in raw:
        return "https://" + raw
    return raw


def handle_raw(text: str) -> str | None:
    """
    Focus mode fast path. Called before LLM in focus mode.
    Returns result string if matched, None if LLM should handle it.
    """
    t = text.strip().lower()
    for pattern, fn in _FAST_PATH:
        m = re.match(pattern, t, re.I)
        if m:
            return fn(m)
    return None  # fall through to LLM


# ── LLM-routed handler ────────────────────────────────────────────────────────

def handle(intent: dict) -> str:
    action = intent.get("action", "")

    if action == "firefox_open":
        return _open(intent.get("url", ""))
    elif action == "firefox_tab_new":
        return _tab_new()
    elif action == "firefox_tab_close":
        return _tab_close()
    elif action == "firefox_navigate":
        return _navigate(intent.get("url", ""))
    elif action == "firefox_back":
        return _back()
    elif action == "firefox_forward":
        return _forward()
    elif action == "firefox_reload":
        return _reload()
    elif action == "firefox_find":
        return _find(intent.get("query", ""))
    elif action == "firefox_click":
        return _click(intent.get("target", ""))
    elif action == "firefox_read":
        return _read()

    return f"Unknown Firefox action: '{action}'"
