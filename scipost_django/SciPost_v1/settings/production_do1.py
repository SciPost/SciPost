from pathlib import Path

import sentry_sdk
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.django import DjangoIntegration

from .base import *

# ==== Project-wide directories ====
DOMAIN_NAME = config("DOMAIN_NAME")
BASE_URL = config("BASE_URL", default=f"https://{DOMAIN_NAME}")

HOME_ROOT = Path("/home/scipost")
WEBAPP_ROOT = HOME_ROOT / "SciPost"

# === Files, media, static ===
FILES_ROOT = WEBAPP_ROOT / "local_files"
LOGS_ROOT = HOME_ROOT / "SciPost_logs"

## Static files (CSS, JavaScript, Images)
STATIC_ROOT = HOME_ROOT / "SciPost_static" / "static"
STATIC_URL = f"{BASE_URL}/static/"

## Media files (user-uploaded content)
MEDIA_ROOT = HOME_ROOT / "SciPost_media" / "media"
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
    "142.93.224.252",
]

## Error reporting
ADMINS = []
MANAGERS = (("J.S.Caux", "J.S.Caux@uva.nl"),)


# === Infrastructure ===
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.memcached.PyMemcacheCache",
        "LOCATION": "unix:/var/run/memcached/memcached.sock",
    }
}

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
EMAIL_HOST = config("EMAIL_HOST")
EMAIL_HOST_USER = config("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD")
EMAIL_PORT = 587

DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default=f"admin@{DOMAIN_NAME}")
SERVER_EMAIL = config("SERVER_EMAIL")

## Webpack handling the static bundles
WEBPACK_LOADER = {
    "DEFAULT": {
        "CACHE": not DEBUG,
        "BUNDLE_DIR_NAME": STATIC_ROOT / "bundles/",
        "STATS_FILE": WEBAPP_ROOT / "webpack-stats.json",
        "POLL_INTERVAL": 0.1,
        "TIMEOUT": None,
        "IGNORE": [r".+\.hot-update.js", r".+\.map"],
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


# === Sentry ===
def traces_sampler(sampling_context):
    import re

    def _matches_in(string):
        """Return a function that takes a list of REs and checks whether the given string matches any of them"""
        return lambda patterns: any(re.search(pattern, string) for pattern in patterns)

    name = sampling_context.get("wsgi_environ", {}).get("PATH_INFO", "")
    name_matches = _matches_in(name)

    # We get approx 20k a day, and we need to stay under 3k
    # a 10% sample rate should be fine
    BASE_RATE = 0.1

    INVALID = [
        "wp-login.php",
        "xmlrpc.php",
    ]

    JUNK = [
        "/messages",
        "/pdf",
        "_hx_sponsors",
        "/rss",
        "/media/",
        "/static/",
    ]

    VERY_COMMON = [
        "journal_tag",  # Publications detail
        "/login",
        "/contributor",
    ]

    COMMON = [
        "/personal_page",
        "/submissions",
    ]

    if name_matches(JUNK + INVALID):
        return 0.0
    elif name_matches(VERY_COMMON):
        return BASE_RATE * 0.05
    elif name_matches(COMMON):
        return BASE_RATE * 0.2

    return BASE_RATE


# Sentry
sentry_sdk.init(
    dsn=config("SENTRY_DSN"),
    integrations=[DjangoIntegration(), CeleryIntegration()],
    enable_tracing=True,
    traces_sampler=traces_sampler,
)

# === CUSTOM VARIABLES ===
JOURNALS_DIR = "SCIPOST_JOURNALS"
