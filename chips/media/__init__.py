from .gels import spotify, youtube

NAME    = "media"
ACTIONS = ["media_control"]
EXAMPLES = spotify.EXAMPLES + youtube.EXAMPLES

_GELS = {
    "spotify": spotify,
    "youtube": youtube,
}


def handle(intent: dict) -> str:
    service = intent.get("service", "spotify").strip().lower()
    gel = _GELS.get(service)
    if not gel:
        return f"Media service '{service}' not supported."
    return gel.handle(intent)
