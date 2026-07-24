# nOS configuration template.
#
# nOS reads credentials from a module named `config.py`, imported directly at
# call time by the chips that need them (see chips/email, chips/discord,
# chips/spotify, chips/youtube). There is NO .env support — the code never reads
# environment variables. Copy this file to `config.py` and fill in real values.
#
#     cp config.example.py config.py
#
# `config.py` is listed in .gitignore and must never be committed. Every value
# below is a placeholder. None of these are real credentials.

# ── Email (Gmail recommended) ─────────────────────────────────────────────────
# For Gmail, use an App Password, not your account password.
# Generate one at: https://myaccount.google.com/apppasswords
EMAIL_ADDRESS  = ""              # your full email address
EMAIL_PASSWORD = ""              # app password (NOT your login password)
IMAP_SERVER    = "imap.gmail.com"
SMTP_SERVER    = "smtp.gmail.com"
SMTP_PORT      = 465

# ── Discord ───────────────────────────────────────────────────────────────────
# Create a bot at: https://discord.com/developers/applications
# Invite it to your server with the "Send Messages" permission.
DISCORD_BOT_TOKEN   = ""         # bot token from the Developer Portal
DISCORD_CHANNEL_IDS = {          # friendly name -> channel ID (Copy ID in Discord)
    "general": "",
}

# ── Spotify ───────────────────────────────────────────────────────────────────
# Create an app at: https://developer.spotify.com/dashboard
# The refresh token requires a one-time OAuth flow; see the Spotify docs.
SPOTIFY_CLIENT_ID     = ""
SPOTIFY_CLIENT_SECRET = ""
SPOTIFY_REFRESH_TOKEN = ""

# ── YouTube ───────────────────────────────────────────────────────────────────
# Get a key at: https://console.developers.google.com (enable YouTube Data API v3)
YOUTUBE_API_KEY = ""
