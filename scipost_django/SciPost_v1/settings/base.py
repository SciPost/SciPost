"""Default Django settings for SciPost project."""

import os
from pathlib import Path
from typing import Any

import django_stubs_ext
from decouple import config
from django.contrib.messages import constants as message_constants
from django.core.exceptions import ImproperlyConfigured
from django.utils.translation import gettext_lazy as _

# Enable Django-type's stub subscripting of models
django_stubs_ext.monkeypatch()

# ==== Project-wide directories ====
SETTINGS_ROOT = Path(__file__).resolve().parent  # SciPost_v1 (base.py -> settings)
DJANGO_ROOT = SETTINGS_ROOT.parent.parent  # scipost_django
WEBAPP_ROOT = DJANGO_ROOT.parent  # SciPostWebApp

# === Files, media, static ===
FILES_ROOT = WEBAPP_ROOT / "local_files"
LOGS_ROOT = FILES_ROOT / "logs"

## Static files (CSS, JavaScript, Images)
STATIC_ROOT = FILES_ROOT / "static"
STATIC_URL = "/static/"
STATICFILES_DIRS = (WEBAPP_ROOT / "static_bundles",)

## Media files (user-uploaded content)
MEDIA_ROOT = FILES_ROOT / "media"
MEDIA_URL = "/media/"

## Secure files (user-uploaded content that is not publicly accessible)
SECURE_ROOT = FILES_ROOT / "secure"
MEDIA_ROOT_SECURE = SECURE_ROOT / "media"
MEDIA_URL_SECURE = "/files/secure/"
### For use in API mail
APIMAIL_MEDIA_ROOT_SECURE = SECURE_ROOT / "apimail"
APIMAIL_MEDIA_URL_SECURE = "/apimail/files/secure/"


def get_secret(setting: str, default: Any = None) -> Any:
    """Get the secret variable or return explicit exception."""
    try:
        return os.environ[setting]
    except KeyError:
        if default is not None:
            return default
        raise ImproperlyConfigured(f"Set the {setting} environment variable")


# === General Django settings ===
DEBUG = False

SECRET_KEY = get_secret("SECRET_KEY")
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

MAX_UPLOAD_SIZE = "2097152"  # Default max attachment size in Bytes; 2MB

# === Infrastructure ===
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": get_secret("DB_NAME"),
        "USER": get_secret("DB_USER"),
        "PASSWORD": get_secret("DB_PWD"),
        "HOST": "127.0.0.1",
        "PORT": "5432",
    }
}

# === Internationalization / Localization ===
LANGUAGE_CODE = "en-us"
LANGUAGES = (("en", _("English")),)
LOCALE_PATHS = (DJANGO_ROOT / "locale",)

USE_I18N = True
USE_L10N = False
USE_TZ = True

TIME_ZONE = "CET"
SHORT_DATE_FORMAT = DATE_FORMAT = "Y-m-d"
DATETIME_FORMAT = "Y-m-d H:i"

# ===  Application definition ===
WSGI_APPLICATION = "SciPost_v1.wsgi.application"
ROOT_URLCONF = "SciPost_v1.urls"

INSTALLED_APPS = [
    # Django
    "django.contrib.admin",
    "django.contrib.admindocs",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.humanize",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.postgres",
    "django.contrib.staticfiles",
    "django.contrib.sites",
    # external
    "corsheaders",
    "crispy_forms",
    "crispy_bootstrap5",
    "dal",  # django-autocomplete-light
    "dal_select2",  # dal with Select2
    "django_celery_results",
    "django_celery_beat",
    "django_countries",
    "django_filters",
    "guardian",
    "maintenance_mode",
    "oauth2_provider",
    "rest_framework",
    "sitesserved",
    "webpack_loader",
    # own apps
    "affiliates",
    "anonymization",
    "api",
    "apimail",
    "blog",
    "careers",
    "colleges",
    "commentaries",
    "comments",
    "common",
    "edadmin",
    "ethics",
    "finances",
    "forums",
    "funders",
    "graphs",
    "guides",
    "helpdesk",
    "invitations",
    "journals",
    "mailing_lists",
    "mails",
    "markup",
    "merger",
    "news",
    "ontology",
    "organizations",
    "petitions",
    "pins",
    "preprints",
    "proceedings",
    "production",
    "profiles",
    "scipost",
    "security",
    "series",
    "sponsors",
    "stats",
    "tasks",
    "submissions",
    "theses",
    "webinars",
]

MIDDLEWARE = [
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django_permissions_policy.PermissionsPolicyMiddleware",
    "maintenance_mode.middleware.MaintenanceModeMiddleware",
    "csp.middleware.CSPMiddleware",
    "oauth2_provider.middleware.OAuth2TokenMiddleware",
    "scipost.middleware.UsernameHeaderMiddleware",
]

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [DJANGO_ROOT / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.template.context_processors.i18n",
                "django.template.context_processors.media",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "scipost.context_processors.roles_processor",
                "scipost.context_processors.domain_processor",
                "scipost.context_processors.scipost_commit_hash_processor",
                "scipost.context_processors.reasonable_url_keyword_processor",
                "journals.context_processors.journals_processor",
                "ontology.context_processors.ontology_processor",
            ],
        },
    },
]

# === Security Settings / Policies ===
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_BROWSER_XSS_FILTER = True
SECURE_HSTS_SECONDS = 15768000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True

SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
CSRF_FAILURE_VIEW = "scipost.views.csrf_failure"

X_FRAME_OPTIONS = "DENY"
REFERRER_POLICY = "same-origin"
CORS_ALLOWED_ORIGINS = ["https://git.scipost.org"]

CSP_FONT_SRC = (
    "'self'",
    "scipost.org",
    "www.scipost.org",
    "'report-sample'",
    "data:",
    "fonts.gstatic.com",
    "cdnjs.cloudflare.com",
    "www.google.com",
    "themes.googleusercontent.com",
)
CSP_FRAME_SRC = (
    "'self'",
    "scipost.org",
    "www.scipost.org",
    "'report-sample'",
    "crossmark.crossref.org",
    "www.google.com",
    "player.vimeo.com",
    "www.youtube-nocookie.com",
    "www.recaptcha.net",
    "www.mendeley.com",
    "plaudit.pub",
)
CSP_IMG_SRC = (
    "'self'",
    "scipost.org",
    "www.scipost.org",
    "'report-sample'",
    "data:",
    "ajax.googleapis.com",
    "assets.crossref.org",
    "licensebuttons.net",
    "crossmark-cdn.crossref.org",
    "www.paypalobjects.com",
    "orcid.org",
    "http://info.orcid.org",
)
CSP_SCRIPT_SRC = (
    "'self'",
    "scipost.org",
    "www.scipost.org",
    "'report-sample'",
    "'unsafe-inline'",
    "ajax.googleapis.com",
    "cdn.mathjax.org",
    "cdnjs.cloudflare.com",
    "crossmark-cdn.crossref.org",
    "www.recaptcha.net",
    "www.gstatic.com",
    "www.gstatic.cn",
    "code.jquery.com",
    "static.mendeley.com",
    "cdn.plot.ly",
    "unpkg.com/htmx.org@1.6.0",
    "unpkg.com/mermaid@9",
)
CSP_STYLE_SRC = (
    "'self'",
    "scipost.org",
    "www.scipost.org",
    "'report-sample'",
    "crossmark-cdn.crossref.org",
    "'unsafe-inline'",
    "ajax.googleapis.com",
    "code.jquery.com",
    "fonts.googleapis.com",
    "cdnjs.cloudflare.com",
)
CSP_INCLUDE_NONCE_IN = ("script-src",)

# === Django Extensions ===
## Django Sites
SITE_ID = 1

## Django Messages
MESSAGE_TAGS = {
    message_constants.DEBUG: "debug",
    message_constants.INFO: "info",
    message_constants.SUCCESS: "success",
    message_constants.WARNING: "warning",
    message_constants.ERROR: "danger",
}

## Django Guardian
GUARDIAN_RENDER_403 = True

## Django Permissions Policy (django-permissions-policy)
PERMISSIONS_POLICY = {
    "accelerometer": [],
    "ambient-light-sensor": [],
    "autoplay": [],
    "camera": [],
    "display-capture": [],
    "encrypted-media": [],
    "fullscreen": [],
    "geolocation": [],
    "gyroscope": [],
    "interest-cohort": [],
    "magnetometer": [],
    "microphone": [],
    "midi": [],
    "payment": [],
    "usb": [],
}

## Email
BULK_EMAIL_THROTTLE = 5
EMAIL_BACKEND = "mails.backends.filebased.EmailBackend"
EMAIL_FILE_PATH = FILES_ROOT / "email/"
EMAIL_SUBJECT_PREFIX = "[SciPost Server] "

MAX_EMAIL_ATTACHMENT_FILE_SIZE = 20000000
MAX_EMAIL_MIME_FILE_SIZE = 25000000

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

## Crispy Forms
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

## OAuth2 Provider
OAUTH2_PROVIDER = {
    "SCOPES": {
        "read": "Read scope",
        "write": "Write scope",
        "introspection": "Introspect token scope",
    },
    "PKCE_REQUIRED": False,
}

## Django REST Framework
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
        "oauth2_provider.contrib.rest_framework.OAuth2Authentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAdminUser",),
    "DEFAULT_FILTER_BACKENDS": [
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
        "django_filters.rest_framework.DjangoFilterBackend",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.LimitOffsetPagination",
    "PAGE_SIZE": 25,
}

# === Integration with external services ===
## iThenticate
ITHENTICATE_USERNAME = get_secret(
    "ITHENTICATE_USERNAME", default="test_ithenticate_username"
)
ITHENTICATE_PASSWORD = get_secret(
    "ITHENTICATE_PASSWORD", default="test_ithenticate_password"
)

## Crossref
CROSSREF_DEBUG = True
CROSSREF_LOGIN_ID = get_secret("CROSSREF_LOGIN_ID")
CROSSREF_LOGIN_PASSWORD = get_secret("CROSSREF_LOGIN_PASSWORD")
CROSSREF_DEPOSIT_EMAIL = get_secret(
    "CROSSREF_DEPOSIT_EMAIL", default="edadmin@scipost.org"
)
CROSSREF_SCHEMA_FILE = "crossref/schemas/crossref5.5.0.xsd"

## CLOCKSS
CLOCKSS_FTP_HOST = get_secret("CLOCKSS_FTP_HOST", default="ftp.clockss.org")
CLOCKSS_FTP_USER = get_secret("CLOCKSS_FTP_USER", default="")
CLOCKSS_FTP_PASSWORD = get_secret("CLOCKSS_FTP_PASSWORD", default="")

## Arxiv
PREPRINT_SERVER_CAPTCHA_AUTH = get_secret("PREPRINT_SERVER_CAPTCHA_AUTH", default="")

## Google reCaptcha
## with Google's global (public test) keys
## https://developers.google.com/recaptcha/docs/faq#id-like-to-run-automated-tests-with-recaptcha-v2-what-should-i-do
RECAPTCHA_PUBLIC_KEY = get_secret(
    "GOOGLE_RECAPTCHA_PUBLIC_KEY",
    default="6LeIxAcTAAAAAJcZVRqyHh71UMIEGNQ_MXjiZKhI",
)
RECAPTCHA_PRIVATE_KEY = get_secret(
    "GOOGLE_RECAPTCHA_PRIVATE_KEY",
    default="6LeIxAcTAAAAAGG-vFI1TnRWxMZNFuojJ4WifJWe",
)

## DOAJ
DOAJ_API_KEY = get_secret("DOAJ_API_KEY", "")

## Celery scheduled tasks
CELERY_BROKER_URL = get_secret("CELERY_BROKER_URL")
CELERY_RESULT_BACKEND = "django-db"
CELERY_RESULT_EXTENDED = True
CELERY_IMPORTS = ("submissions.tasks", "ethics.tasks")

## Mailchimp
MAILCHIMP_DATABASE_CODE = get_secret("MAILCHIMP_DATABASE_CODE", default="us6")
MAILCHIMP_API_USER = get_secret("MAILCHIMP_API_USER", default="test_API-user")
MAILCHIMP_API_KEY = get_secret("MAILCHIMP_API_KEY", default="test_API-key")

## Mailgun
MAILGUN_API_KEY = get_secret("MAILGUN_API_KEY", default="")
MAILGUN_STORED_MESSAGES_RETENTION_DAYS = 3

## Have I Been Pwned
HAVE_I_BEEN_PWNED_TOKEN = get_secret("HAVE_I_BEEN_PWNED_TOKEN")
HAVE_I_BEEN_PWNED_API_KEY = get_secret("HAVE_I_BEEN_PWNED_API_KEY")

## GitLab
GITLAB_ROOT = "SciPost"
GITLAB_URL = "git.scipost.org"
GITLAB_KEY = get_secret("GITLAB_KEY")

## ORCID
ORCID_CLIENT_ID = get_secret("ORCID_CLIENT_ID")
ORCID_CLIENT_SECRET = get_secret("ORCID_CLIENT_SECRET")

## SLACK
SLACK_WEBHOOK_URL_MAILGUN_ALERTS = get_secret("SLACK_WEBHOOK_URL_MAILGUN_ALERTS")

## Discourse
DISCOURSE_BASE_URL = "https://disc.scipost.org"
DISCOURSE_SSO_SECRET = get_secret("DISCOURSE_SSO_SECRET")

# === Authentication settings ===
LOGIN_URL = "/login/"
AUTHENTICATION_BACKENDS = (
    "django.contrib.auth.backends.ModelBackend",
    "guardian.backends.ObjectPermissionBackend",
    "oauth2_provider.backends.OAuth2Backend",
)
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
    "django.contrib.auth.hashers.BCryptPasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {
            "min_length": 8,
        },
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# === Logging ===
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "[%(asctime)s] %(levelname)s | %(module)s | %(funcName)s (%(lineno)d) | %(message)s"
        },
    },
    "handlers": {
        "scipost_file_arxiv": {
            "level": "INFO",
            "class": "logging.FileHandler",
            "filename": LOGS_ROOT / "arxiv.log",
            "formatter": "verbose",
        },
        "scipost_file_chemrxiv": {
            "level": "INFO",
            "class": "logging.FileHandler",
            "filename": LOGS_ROOT / "chemrxiv.log",
            "formatter": "verbose",
        },
        "scipost_file_doi": {
            "level": "INFO",
            "class": "logging.FileHandler",
            "filename": LOGS_ROOT / "doi.log",
            "formatter": "verbose",
        },
        "api_file": {
            "level": "DEBUG",
            "class": "logging.FileHandler",
            "filename": LOGS_ROOT / "api.log",
            "formatter": "verbose",
        },
        "oauth_file": {
            "level": "DEBUG",
            "class": "logging.FileHandler",
            "filename": LOGS_ROOT / "oauth.log",
            "formatter": "verbose",
        },
        "submission_fellowship_updates": {
            "level": "INFO",
            "class": "logging.FileHandler",
            "filename": LOGS_ROOT / "submission_fellowship_updates.log",
            "formatter": "verbose",
        },
    },
    "loggers": {
        "scipost.services.arxiv": {
            "handlers": ["scipost_file_arxiv"],
            "level": "INFO",
            "propagate": True,
            "formatter": "simple",
        },
        "scipost.services.chemrxiv": {
            "handlers": ["scipost_file_chemrxiv"],
            "level": "INFO",
            "propagate": True,
            "formatter": "simple",
        },
        "scipost.services.doi": {
            "handlers": ["scipost_file_doi"],
            "level": "INFO",
            "propagate": True,
            "formatter": "simple",
        },
        "oauthlib": {
            "handlers": ["oauth_file"],
            "level": "DEBUG",
            "propagate": False,
            "formatter": "verbose",
        },
        "api": {
            "handlers": ["api_file"],
            "level": "DEBUG",
            "propagate": False,
            "formatter": "verbose",
        },
        "oauth2_provider": {
            "handlers": ["oauth_file"],
            "level": "DEBUG",
            "propagate": False,
            "formatter": "verbose",
        },
        "submissions.fellowships.update": {
            "handlers": ["submission_fellowship_updates"],
            "level": "INFO",
            "propagate": False,
            "formatter": "verbose",
        },
    },
}

# === CUSTOM VARIABLES ===
JOURNALS_DIR = "journals"


def get_latest_commit_hash():
    import subprocess

    try:
        commit_hash = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=DJANGO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        return commit_hash
    except subprocess.CalledProcessError:
        return None


SCIPOST_COMMIT_HASH = get_latest_commit_hash()
SCIPOST_VERSION = f"#{SCIPOST_COMMIT_HASH[:8]}" if SCIPOST_COMMIT_HASH else "1.0"
SCIPOST_MAILTO_ADDRESS = "techsupport@scipost.org"
SCIPOST_USER_AGENT = (
    f"SciPost/{SCIPOST_VERSION} (https://scipost.org; mailto:{SCIPOST_MAILTO_ADDRESS})"
)
