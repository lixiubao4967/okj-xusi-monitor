# NOA Dance Academy monitor configuration
# Fill in your credentials before running

# --- Login credentials ---
NOA_EMAIL = "your_email@example.com"
NOA_PASSWORD = "your_password"

# --- Target class URL ---
CLASS_URL = "https://www.noadance.com/reserve/?tn=G&g=99&l=01&i=1472&b=2&tf=1800&tt=1915&wd=3"
LOGIN_URL = "https://noaonline.jp/login/"

# --- Check interval (seconds) ---
# 300 = every 5 minutes; 60 = every 1 minute
CHECK_INTERVAL = 300

# --- Notification methods (set to True to enable) ---
NOTIFY_MACOS = True       # macOS desktop notification
NOTIFY_LINE = False       # LINE Notify (set LINE_TOKEN below)
NOTIFY_EMAIL = False      # Email (configure SMTP settings below)

# LINE Notify token (get from https://notify-bot.line.me/)
LINE_TOKEN = ""

# Email settings (Gmail example)
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = ""
SMTP_PASS = ""            # Use app password for Gmail
NOTIFY_TO_EMAIL = ""
