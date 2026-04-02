import json
import re
import ollama

MODEL = "llama3"

SYSTEM_PROMPT = """You are an OS intent parser. Parse the user's command into a JSON action.
Only respond with valid JSON. No explanation. No markdown. No code blocks.

Available actions:
- open_app: target (app name)
- close_app: target (app name)
- file_search: query (search term)
- file_create: name (filename/dirname), path (optional, default ~), type (file|dir)
- file_delete: path (file path)
- file_move: src (source path), dest (destination path)
- web_search: query (search query)
- media_control: service (spotify|youtube), action (play|pause|next|previous|search|volume), query (for search), value (for volume 0-100)
- send_message: service (discord|email), channel (for discord), to (for email), message (content), subject (for email)
- system_settings: setting (volume|brightness|wifi), action (set|get|connect), value (0-100 for volume/brightness), network (for wifi connect)
- install_app: target (app name), action (install|uninstall)
- get_data: source (email|calendar|files), query (optional filter)
- unknown: reason (brief explanation)

For commands with multiple actions, return a JSON array:
"open firefox and search for arch linux" → [{"action": "open_app", "target": "firefox"}, {"action": "web_search", "query": "arch linux"}]
"create a file called notes.txt and move it to documents" → [{"action": "file_create", "name": "notes.txt", "type": "file"}, {"action": "file_move", "src": "~/notes.txt", "dest": "~/Documents/notes.txt"}]

Use session history to resolve references like "it", "that", "the file", "do that again":
If the user says "move it to surya/" and the last command created ~/notes.txt, resolve src to ~/notes.txt.
If the user says "do that again", repeat the last intent from history.
If the user says "turn it up a bit" after setting volume to 50, increment by ~10.

Examples:
"open firefox" → {"action": "open_app", "target": "firefox"}
"close spotify" → {"action": "close_app", "target": "spotify"}
"install discord" → {"action": "install_app", "target": "discord", "action_type": "install"}
"get discord" → {"action": "install_app", "target": "discord", "action_type": "install"}
"remove vlc" → {"action": "install_app", "target": "vlc", "action_type": "uninstall"}
"uninstall vlc" → {"action": "install_app", "target": "vlc", "action_type": "uninstall"}
"delete firefox" → {"action": "install_app", "target": "firefox", "action_type": "uninstall"}
"get rid of spotify" → {"action": "install_app", "target": "spotify", "action_type": "uninstall"}
"what emails do I have" → {"action": "get_data", "source": "email"}
"set volume to 50" → {"action": "system_settings", "setting": "volume", "action": "set", "value": 50}
"turn brightness down to 40" → {"action": "system_settings", "setting": "brightness", "action": "set", "value": 40}
"search for arch linux wiki" → {"action": "web_search", "query": "arch linux wiki"}
"find my resume" → {"action": "file_search", "query": "resume"}
"create a folder called projects" → {"action": "file_create", "name": "projects", "type": "dir"}
"pause spotify" → {"action": "media_control", "service": "spotify", "action": "pause"}
"next song" → {"action": "media_control", "service": "spotify", "action": "next"}
"send a discord message in general saying hello" → {"action": "send_message", "service": "discord", "channel": "general", "message": "hello"}
"what wifi am I on" → {"action": "system_settings", "setting": "wifi", "action": "get"}"""


def parse_intent(user_input: str, context: str = "", session_history: list = []):
    """Send user input to LLaMA and return parsed intent as dict or list of dicts."""
    system = SYSTEM_PROMPT
    if session_history:
        history_block = "\n".join(f"  {i+1}. {entry}" for i, entry in enumerate(session_history))
        system += f"\n\nSession history (use to resolve 'it', 'that', 'do that again', etc.):\n{history_block}"
    if context:
        system += f"\n\nRelevant past commands for context:\n{context}"
    try:
        response = ollama.chat(
            model=MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_input},
            ],
            options={"temperature": 0.0},
        )
        raw = response["message"]["content"].strip()
        return _extract_json(raw, user_input)
    except Exception as e:
        return {"action": "unknown", "reason": f"Model error: {e}"}


def _extract_json(raw: str, original_input: str):
    """Extract JSON from model response. Returns dict or list of dicts."""
    # Strip markdown code blocks if present
    raw = re.sub(r"```(?:json)?\s*", "", raw).strip("` \n")

    # Try direct parse
    try:
        data = json.loads(raw)
        if isinstance(data, list) and all(isinstance(i, dict) and "action" in i for i in data):
            return data
        if isinstance(data, dict) and "action" in data:
            return data
    except json.JSONDecodeError:
        pass

    # Try to find a [...] array first
    match = re.search(r"\[.*?\]", raw, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            if isinstance(data, list) and all(isinstance(i, dict) and "action" in i for i in data):
                return data
        except json.JSONDecodeError:
            pass

    # Try to find first {...} block
    match = re.search(r"\{[^{}]*\}", raw, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            if isinstance(data, dict) and "action" in data:
                return data
        except json.JSONDecodeError:
            pass

    # Fallback: retry with stricter prompt
    return _retry_parse(original_input)


def _retry_parse(user_input: str) -> dict:
    """Retry with an even stricter one-shot prompt."""
    strict_prompt = f'Respond with ONLY a JSON object, nothing else.\nParse: "{user_input}"\nJSON:'
    try:
        response = ollama.generate(
            model=MODEL,
            prompt=strict_prompt,
            options={"temperature": 0.0},
        )
        raw = response["response"].strip()
        raw = re.sub(r"```(?:json)?\s*", "", raw).strip("` \n")
        match = re.search(r"\{[^{}]*\}", raw, re.DOTALL)
        if match:
            data = json.loads(match.group())
            if isinstance(data, dict) and "action" in data:
                return data
    except Exception:
        pass

    return {"action": "unknown", "reason": f'Could not parse: "{user_input}"'}
