"""
Static constants used throughout the ALL1 Video Downloader Bot.

These values never change at runtime and are not stored in the database.
Anything that an admin should be able to edit belongs in the database
(see database/db_manager.py) instead of here.
"""

# ---------------------------------------------------------------------------
# Platform identifiers
# ---------------------------------------------------------------------------
PLATFORM_YOUTUBE = "youtube"
PLATFORM_TIKTOK = "tiktok"
PLATFORM_FACEBOOK = "facebook"

SUPPORTED_PLATFORMS = [PLATFORM_YOUTUBE, PLATFORM_TIKTOK, PLATFORM_FACEBOOK]

PLATFORM_LABELS = {
    PLATFORM_YOUTUBE: "YouTube",
    PLATFORM_TIKTOK: "TikTok",
    PLATFORM_FACEBOOK: "Facebook",
}

PLATFORM_ICONS = {
    PLATFORM_YOUTUBE: "📺",
    PLATFORM_TIKTOK: "🎵",
    PLATFORM_FACEBOOK: "📘",
}

PLATFORM_DOMAINS = {
    PLATFORM_YOUTUBE: ("youtube.com", "youtu.be", "m.youtube.com", "music.youtube.com"),
    PLATFORM_TIKTOK: ("tiktok.com", "vm.tiktok.com", "vt.tiktok.com"),
    PLATFORM_FACEBOOK: ("facebook.com", "fb.watch", "m.facebook.com", "web.facebook.com"),
}

# ---------------------------------------------------------------------------
# Callback data prefixes (used to route CallbackQuery updates)
# ---------------------------------------------------------------------------
CB_MAIN_MENU = "menu:main"
CB_HOME = "menu:home"
CB_CLOSE = "menu:close"
CB_BACK = "menu:back"
CB_CANCEL = "menu:cancel"

CB_PLATFORM_PREFIX = "platform:"          # platform:youtube
CB_CHECK_JOIN = "forcejoin:check"

CB_HELP = "info:help"
CB_CONTACT = "info:contact"
CB_DONATE = "info:donate"
CB_ABOUT = "info:about"
CB_STATS_ME = "info:mystats"

CB_QUALITY_PREFIX = "quality:"            # quality:720p

CB_ADMIN_PANEL = "admin:panel"
CB_ADMIN_STATS = "admin:stats"
CB_ADMIN_BROADCAST = "admin:broadcast"
CB_ADMIN_PLATFORMS = "admin:platforms"
CB_ADMIN_TOGGLE_PLATFORM_PREFIX = "admin:toggleplat:"
CB_ADMIN_BAN = "admin:ban"
CB_ADMIN_UNBAN = "admin:unban"
CB_ADMIN_ADMINS = "admin:admins"
CB_ADMIN_ADD_ADMIN = "admin:addadmin"
CB_ADMIN_REMOVE_ADMIN = "admin:removeadmin"
CB_ADMIN_SETTINGS = "admin:settings"
CB_ADMIN_SET_WELCOME = "admin:setwelcome"
CB_ADMIN_SET_CONTACT = "admin:setcontact"
CB_ADMIN_SET_DONATE = "admin:setdonate"
CB_ADMIN_SET_COOLDOWN = "admin:setcooldown"
CB_ADMIN_FORCEJOIN = "admin:forcejoin"
CB_ADMIN_FORCEJOIN_TOGGLE = "admin:forcejointoggle"
CB_ADMIN_FORCEJOIN_ADD = "admin:forcejoinadd"
CB_ADMIN_FORCEJOIN_REMOVE_PREFIX = "admin:forcejoinrm:"
CB_ADMIN_BACK = "admin:back"

# ---------------------------------------------------------------------------
# Conversation / state keys (stored in context.user_data)
# ---------------------------------------------------------------------------
STATE_AWAITING_URL = "awaiting_url"
STATE_AWAITING_BROADCAST = "awaiting_broadcast"
STATE_AWAITING_BAN_ID = "awaiting_ban_id"
STATE_AWAITING_BAN_REASON = "awaiting_ban_reason"
STATE_AWAITING_UNBAN_ID = "awaiting_unban_id"
STATE_AWAITING_ADD_ADMIN = "awaiting_add_admin"
STATE_AWAITING_REMOVE_ADMIN = "awaiting_remove_admin"
STATE_AWAITING_WELCOME_MSG = "awaiting_welcome_msg"
STATE_AWAITING_CONTACT_INFO = "awaiting_contact_info"
STATE_AWAITING_DONATE_INFO = "awaiting_donate_info"
STATE_AWAITING_COOLDOWN = "awaiting_cooldown"
STATE_AWAITING_FORCEJOIN_CHANNEL = "awaiting_forcejoin_channel"
STATE_SELECTED_PLATFORM = "selected_platform"
STATE_PENDING_VIDEO_INFO = "pending_video_info"

# ---------------------------------------------------------------------------
# Default settings keys (mirrors keys stored in the `settings` DB table)
# ---------------------------------------------------------------------------
SETTING_WELCOME_MESSAGE = "welcome_message"
SETTING_CONTACT_INFO = "contact_info"
SETTING_DONATE_INFO = "donate_info"
SETTING_COOLDOWN_SECONDS = "cooldown_seconds"
SETTING_FORCE_JOIN_ENABLED = "force_join_enabled"
SETTING_BAN_MESSAGE = "ban_message"

DEFAULT_WELCOME_MESSAGE = (
    "👋 <b>Welcome to ALL1 Video Downloader Bot!</b>\n\n"
    "I can download videos directly from:\n"
    "📺 YouTube\n"
    "🎵 TikTok\n"
    "📘 Facebook\n\n"
    "Choose a platform below to get started."
)

DEFAULT_CONTACT_INFO = "Contact: @your_admin_username"
DEFAULT_DONATE_INFO = "☕ If you enjoy this bot, consider supporting the project!"
DEFAULT_COOLDOWN_SECONDS = 30
DEFAULT_BAN_MESSAGE = (
    "🚫 You are currently banned from using this bot.\n\n"
    "Please contact the administrator.\n\n"
    "Contact:\n{contact}"
)

# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------
MAX_URL_LENGTH = 2048
DOWNLOAD_TIMEOUT_SECONDS = 600
QUEUE_MAX_CONCURRENT_DOWNLOADS = 3
