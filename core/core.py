"""
Core — intent engine.
Reads nos.rig on startup, builds system prompt dynamically from loaded chip/gel EXAMPLES.
Fast path: regex for unambiguous commands. LLM path: 3B model, 8B fallback.
"""
import json
import re
import importlib
import subprocess
import time
import tomllib
from pathlib import Path
import ollama

MODEL_FAST = "llama3.2:3b"
MODEL_FULL = "llama3"

_RIG_PATH = Path(__file__).parent.parent / "nos.rig"

_PROMPT_BASE = """You are an OS intent parser. Parse the user's command into a JSON action.
Only respond with valid JSON. No explanation. No markdown. No code blocks.

For commands with multiple actions, return a JSON array:
"open firefox and search for arch linux" → [{"action": "open_app", "target": "firefox"}, {"action": "web_search", "query": "arch linux"}]
"create a file called notes.txt and move it to documents" → [{"action": "file_create", "name": "notes.txt", "type": "file"}, {"action": "file_move", "src": "~/notes.txt", "dest": "~/Documents/notes.txt"}]

Use session history to resolve references like "it", "that", "the file", "do that again":
If the user says "move it to surya/" and the last command created ~/notes.txt, resolve src to ~/notes.txt.
If the user says "do that again", repeat the last intent from history.
If the user says "turn it up a bit" after setting volume to 50, increment by ~10.

If no action matches, return: {"action": "unknown", "reason": "<brief explanation>"}

Examples:
"""

SYSTEM_PROMPT = ""


def load(rig_path: Path = _RIG_PATH) -> None:
    """Build system prompt from chip/gel EXAMPLES defined in nos.rig."""
    global SYSTEM_PROMPT

    with open(rig_path, "rb") as f:
        rig = tomllib.load(f)

    chips_conf = rig.get("chips", {})
    enabled    = chips_conf.get("enabled", [])

    examples = []
    for chip_name in enabled:
        chip = importlib.import_module(f"chips.{chip_name}")
        examples.extend(getattr(chip, "EXAMPLES", []))

    SYSTEM_PROMPT = _PROMPT_BASE + "\n".join(examples)


def _ensure_ollama(max_wait: int = 30) -> bool:
    """Verify Ollama is running. If not, restart it and wait up to max_wait seconds."""
    try:
        ollama.list()
        return True
    except Exception:
        pass

    try:
        subprocess.run(["systemctl", "restart", "ollama"], capture_output=True, timeout=10)
    except Exception:
        return False

    deadline = time.time() + max_wait
    while time.time() < deadline:
        try:
            ollama.list()
            return True
        except Exception:
            time.sleep(1)

    return False


def _active_model() -> str:
    try:
        models = [m.model for m in ollama.list().models]
        if any(MODEL_FAST in m for m in models):
            return MODEL_FAST
    except Exception:
        pass
    return MODEL_FULL


# ── Regex fast path ─────────────────────────────────────────────────────────────

_OPEN        = re.compile(r"^(?:open|launch|start|run)\s+(.+)$", re.I)
_CLOSE       = re.compile(r"^(?:close|kill|quit|exit)\s+(.+)$", re.I)
_VOL_SET     = re.compile(r"(?:set\s+)?volume\s+(?:to\s+)?(\d{1,3})%?$", re.I)
_VOL_UP      = re.compile(r"volume\s+up|turn\s+(?:it\s+)?up|louder", re.I)
_VOL_DOWN    = re.compile(r"volume\s+down|turn\s+(?:it\s+)?down|quieter|softer", re.I)
_VOL_MUTE    = re.compile(r"^mute|^unmute", re.I)
_VOL_GET     = re.compile(r"^(?:what(?:'s|\s+is)\s+(?:the\s+)?volume|volume\s*\?)$", re.I)
_BRIGHT_SET  = re.compile(r"(?:set\s+)?brightness\s+(?:to\s+)?(\d{1,3})%?$", re.I)
_BRIGHT_UP   = re.compile(r"brightness\s+up|brighter", re.I)
_BRIGHT_DOWN = re.compile(r"brightness\s+down|dimmer", re.I)
_WIFI_GET    = re.compile(r"^(?:what\s+wifi|wifi\s+status|what(?:'s|\s+is)\s+(?:my\s+)?wifi|am\s+i\s+connected)", re.I)
_WIFI_CON    = re.compile(r"^connect\s+(?:to\s+)?(.+)$", re.I)
_SEARCH      = re.compile(r"^(?:search(?:\s+for)?|google|look\s+up)\s+(.+)$", re.I)
_INSTALL     = re.compile(r"^(?:install|get)\s+(.+)$", re.I)
_UNINSTALL   = re.compile(r"^(?:uninstall|remove|delete)\s+(.+)$", re.I)
_FIND        = re.compile(r"^(?:find|search\s+for\s+(?:a\s+)?file|locate)\s+(.+)$", re.I)

_CONVERSATIONAL = re.compile(
    r"^(?:hello|hi|hey|thanks|thank you|ok|okay|cool|great|good|nice|yes|no|sure|whatever)[\s!.]*$", re.I
)


def _fast_parse(text: str):
    t = text.strip()

    if _CONVERSATIONAL.match(t):
        return {"action": "unknown", "reason": "conversational input"}

    m = _OPEN.match(t)
    if m:
        return {"action": "open_app", "target": m.group(1).strip()}

    m = _CLOSE.match(t)
    if m:
        return {"action": "close_app", "target": m.group(1).strip()}

    m = _VOL_SET.match(t)
    if m:
        return {"action": "system_settings", "setting": "volume", "action_type": "set", "value": int(m.group(1))}

    if _VOL_UP.search(t):
        return {"action": "system_settings", "setting": "volume", "action_type": "set", "value": "+10"}

    if _VOL_DOWN.search(t):
        return {"action": "system_settings", "setting": "volume", "action_type": "set", "value": "-10"}

    if _VOL_MUTE.match(t):
        return {"action": "system_settings", "setting": "volume", "action_type": "mute"}

    if _VOL_GET.match(t):
        return {"action": "system_settings", "setting": "volume", "action_type": "get"}

    m = _BRIGHT_SET.match(t)
    if m:
        return {"action": "system_settings", "setting": "brightness", "action_type": "set", "value": int(m.group(1))}

    if _BRIGHT_UP.search(t):
        return {"action": "system_settings", "setting": "brightness", "action_type": "set", "value": "+10"}

    if _BRIGHT_DOWN.search(t):
        return {"action": "system_settings", "setting": "brightness", "action_type": "set", "value": "-10"}

    if _WIFI_GET.match(t):
        return {"action": "system_settings", "setting": "wifi", "action_type": "get"}

    m = _WIFI_CON.match(t)
    if m and not _OPEN.match(t) and "password" not in t.lower():
        return {"action": "system_settings", "setting": "wifi", "action_type": "connect", "network": m.group(1).strip()}

    m = _SEARCH.match(t)
    if m:
        return {"action": "web_search", "query": m.group(1).strip()}

    m = _INSTALL.match(t)
    if m:
        return {"action": "install_app", "target": m.group(1).strip(), "action_type": "install"}

    m = _UNINSTALL.match(t)
    if m:
        return {"action": "install_app", "target": m.group(1).strip(), "action_type": "uninstall"}

    m = _FIND.match(t)
    if m:
        return {"action": "file_search", "query": m.group(1).strip()}

    return None


def parse_intent(user_input: str, context: str = "", session_history: list = []):
    """Turn a raw command into an intent dict (or list of dicts for multi-step).

    Path and failure modes:
    1. Regex fast path (_fast_parse) handles unambiguous commands with no LLM
       call at all — open/close, volume, brightness, wifi, search, install, find.
       Conversational filler returns {"action": "unknown"}.
    2. Otherwise the LLM path runs. If Ollama is down, _ensure_ollama tries one
       `systemctl restart ollama` and waits up to 30s; on failure this returns
       {"action": "unknown"} with a hint to start Ollama manually.
    3. The active model is llama3.2:3b if present, else llama3. session_history
       and recalled `context` are appended to the system prompt to resolve
       references like "it"/"that". NOTE: num_ctx is never set, so Ollama uses
       its default context window regardless of model capacity.
    4. Model output is parsed by _extract_json. Any exception from the chat call
       returns {"action": "unknown", "reason": "Model error: ..."}.

    Returns a dict, or a list of dicts, always containing an "action" key.
    """
    fast = _fast_parse(user_input)
    if fast is not None:
        return fast

    if not _ensure_ollama():
        return {"action": "unknown", "reason": "Ollama is not responding and could not be restarted. Run: systemctl start ollama"}

    model  = _active_model()
    system = SYSTEM_PROMPT
    if session_history:
        history_block = "\n".join(f"  {i+1}. {entry}" for i, entry in enumerate(session_history))
        system += f"\n\nSession history (use to resolve 'it', 'that', 'do that again', etc.):\n{history_block}"
    if context:
        system += f"\n\nRelevant past commands for context:\n{context}"

    try:
        response = ollama.chat(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user",   "content": user_input},
            ],
            options={"temperature": 0.0},
        )
        raw = response["message"]["content"].strip()
        return _extract_json(raw, user_input)
    except Exception as e:
        return {"action": "unknown", "reason": f"Model error: {e}"}


def _extract_json(raw: str, original_input: str):
    """Coerce raw model text into a valid intent, escalating through fallbacks.

    Tries, in order: (1) strip code fences and json.loads the whole string;
    (2) regex-extract the first [...] array; (3) regex-extract the first {...}
    object. If all three fail, hands off to _retry_parse for one more LLM call.
    """
    raw = re.sub(r"```(?:json)?\s*", "", raw).strip("` \n")

    try:
        data = json.loads(raw)
        if isinstance(data, list) and all(isinstance(i, dict) and "action" in i for i in data):
            return data
        if isinstance(data, dict) and "action" in data:
            return data
    except json.JSONDecodeError:
        pass

    match = re.search(r"\[.*?\]", raw, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            if isinstance(data, list) and all(isinstance(i, dict) and "action" in i for i in data):
                return data
        except json.JSONDecodeError:
            pass

    match = re.search(r"\{[^{}]*\}", raw, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            if isinstance(data, dict) and "action" in data:
                return data
        except json.JSONDecodeError:
            pass

    return _retry_parse(original_input)


def _retry_parse(user_input: str) -> dict:
    """Last-resort re-parse: ONE more LLM call with a stripped-down strict prompt.

    This is the only retry in the pipeline. It drops the full system prompt and
    asks (via ollama.generate) for a bare JSON object, then regex-extracts the
    first {...}. If that also fails or raises, returns
    {"action": "unknown", "reason": "Could not parse: ..."} and the command is
    reported to the user as not understood. There is no third attempt.
    """
    strict_prompt = f'Respond with ONLY a JSON object, nothing else.\nParse: "{user_input}"\nJSON:'
    try:
        response = ollama.generate(
            model=_active_model(),
            prompt=strict_prompt,
            options={"temperature": 0.0},
        )
        raw   = response["response"].strip()
        raw   = re.sub(r"```(?:json)?\s*", "", raw).strip("` \n")
        match = re.search(r"\{[^{}]*\}", raw, re.DOTALL)
        if match:
            data = json.loads(match.group())
            if isinstance(data, dict) and "action" in data:
                return data
    except Exception:
        pass

    return {"action": "unknown", "reason": f'Could not parse: "{user_input}"'}
