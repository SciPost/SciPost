from .base import *

# ==== Project-wide directories ====
DOMAIN_NAME = "scipost-staging.org"
BASE_URL = f"https://{DOMAIN_NAME}"

HOME_ROOT = Path("/home/scipost")
WEBAPP_ROOT = HOME_ROOT / "SciPost"

# === Files, media, static ===
FILES_ROOT = WEBAPP_ROOT / "local_files"
LOGS_ROOT = FILES_ROOT / "logs"

## Static files (CSS, JavaScript, Images)
STATIC_ROOT = WEBAPP_ROOT / "static"
STATIC_URL = f"{BASE_URL}/static/"

## Media files (user-uploaded content)
MEDIA_ROOT = WEBAPP_ROOT / "media"
MEDIA_URL = f"{BASE_URL}/media/"

## Secure files (user-uploaded content that is not publicly accessible)
SECURE_ROOT = FILES_ROOT / "secure"
MEDIA_ROOT_SECURE = SECURE_ROOT / "media"
### For use in API mail
APIMAIL_MEDIA_ROOT_SECURE = SECURE_ROOT / "apimail"


# === General Django settings ===
DEBUG = False
ALLOWED_HOSTS = [
    DOMAIN_NAME,
    f"www.{DOMAIN_NAME}",
    "localhost",
    "157.245.73.188",
]

## Error reporting
ADMINS = []
MANAGERS = (("J.S.Caux", "J.S.Caux@uva.nl"),)

# === Infrastructure ===
CACHES = {}

# ===  Application definition ===
WSGI_APPLICATION = "SciPost_v1.wsgi_staging_do1.application"

# === Security Settings / Policies ===
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

CSRF_TRUSTED_ORIGINS = [
    f"https://{DOMAIN_NAME}",
    f"https://*.{DOMAIN_NAME}",
]

CSP_REPORT_URI = config("CSP_SENTRY")
CSP_REPORT_ONLY = False

# === Django Extensions ===
## Email
EMAIL_BACKEND = "mails.backends.filebased.ModelEmailBackend"
EMAIL_BACKEND_ORIGINAL = "django.core.mail.backends.dummy.EmailBackend"

## Webpack handling the static bundles
WEBPACK_LOADER = {
    "DEFAULT": {
        "CACHE": not DEBUG,
        "BUNDLE_DIR_NAME": WEBAPP_ROOT / "static_bundles/" / "bundles/",
        "STATS_FILE": WEBAPP_ROOT / "webpack-stats.json",
        "POLL_INTERVAL": 0.1,
        "TIMEOUT": None,
        "IGNORE": [".+\.hot-update.js", ".+\.map"],
    }
}


# === Logging ===
LOGGING["handlers"]["scipost_file_arxiv"]["filename"] = LOGS_ROOT / "arxiv.log"
LOGGING["handlers"]["scipost_file_chemrxiv"]["filename"] = LOGS_ROOT / "chemrxiv.log"
LOGGING["handlers"]["scipost_file_doi"]["filename"] = LOGS_ROOT / "doi.log"
LOGGING["handlers"]["api_file"]["filename"] = LOGS_ROOT / "api.log"
LOGGING["handlers"]["oauth_file"]["filename"] = LOGS_ROOT / "oauth.log"
LOGGING["handlers"]["submission_fellowship_updates"]["filename"] = (
    LOGS_ROOT / "submission_fellowship_updates.log"
)

# === CUSTOM VARIABLES ===
JOURNALS_DIR = "SCIPOST_JOURNALS"