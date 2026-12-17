"""Default Django settings for SciPost project."""

from pathlib import Path
from typing import Any

import django_stubs_ext
from decouple import config
from django.contrib.messages import constants as message_constants
from django.utils.translation import gettext_lazy as _

# Enable Django-type's stub subscripting of models
django_stubs_ext.monkeypatch()


def config_path(path: str, default: Any = None) -> Path:
    return config(path, default=default, cast=Path)


# ==== Project-wide directories ====
CURRENT_DIR = Path(__file__).resolve().parent
SETTINGS_ROOT = config_path("SETTINGS_ROOT", CURRENT_DIR)  # SciPost_v1
DJANGO_ROOT = config_path("DJANGO_ROOT", SETTINGS_ROOT.parent.parent)  # scipost_django
WEBAPP_ROOT = config_path("WEBAPP_ROOT", DJANGO_ROOT.parent)  # SciPostWebApp

# === Files, media, static ===
FILES_ROOT = config_path("FILES_ROOT", WEBAPP_ROOT / "local_files")
LOGS_ROOT = config_path("LOGS_ROOT", FILES_ROOT / "logs")

## Static files (CSS, JavaScript, Images)
STATIC_ROOT = config_path("STATIC_ROOT", FILES_ROOT / "static")
STATIC_URL = "/static/"
STATICFILES_DIRS = (WEBAPP_ROOT / "static_bundles",)

## Media files (user-uploaded content)
MEDIA_ROOT = config_path("MEDIA_ROOT", FILES_ROOT / "media")
MEDIA_URL = "/media/"

## Secure files (user-uploaded content that is not publicly accessible)
SECURE_ROOT = config_path("SECURE_ROOT", FILES_ROOT / "secure")
MEDIA_ROOT_SECURE = config_path("MEDIA_ROOT_SECURE", SECURE_ROOT / "media")
MEDIA_URL_SECURE = "/files/secure/"
### For use in API mail
APIMAIL_MEDIA_ROOT_SECURE = config_path(
    "APIMAIL_MEDIA_ROOT_SECURE", SECURE_ROOT / "apimail"
)
APIMAIL_MEDIA_URL_SECURE = "/apimail/files/secure/"

# === General Django settings ===
DEBUG = False

SECRET_KEY = config("SECRET_KEY")
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

# Default max attachment size in Bytes; 2MB
MAX_UPLOAD_SIZE = config("MAX_UPLOAD_SIZE", default=2097152, cast=int)

# === Infrastructure ===
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("DB_NAME"),
        "USER": config("DB_USER"),
        "PASSWORD": config("DB_PWD"),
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

TIME_ZONE = config("TIME_ZONE", default="UTC")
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

# iThenticate Python API credentials
TCA_TENANT = config("TCA_TENANT")
TCA_API_KEY = config("TCA_API_KEY")
TCA_INTEGRATION_NAME = config("TCA_INTEGRATION_NAME")
TCA_INTEGRATION_VERSION = config("TCA_INTEGRATION_VERSION")
TCA_WEBHOOK_SIGNING_SECRET = config("TCA_WEBHOOK_SIGNING_SECRET")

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
ITHENTICATE_USERNAME = config("ITHENTICATE_USERNAME", default="")
ITHENTICATE_PASSWORD = config("ITHENTICATE_PASSWORD", default="")

## Crossref
CROSSREF_DEBUG = True
CROSSREF_LOGIN_ID = config("CROSSREF_LOGIN_ID", default="")
CROSSREF_LOGIN_PASSWORD = config("CROSSREF_LOGIN_PASSWORD", default="")
CROSSREF_DEPOSIT_EMAIL = config("CROSSREF_DEPOSIT_EMAIL", default="edadmin@scipost.org")
CROSSREF_SCHEMA_FILE = "crossref/schemas/crossref5.5.0.xsd"

## CLOCKSS
CLOCKSS_FTP_HOST = config("CLOCKSS_FTP_HOST", default="ftp.clockss.org")
CLOCKSS_FTP_USER = config("CLOCKSS_FTP_USER", default="")
CLOCKSS_FTP_PASSWORD = config("CLOCKSS_FTP_PASSWORD", default="")

## Arxiv
PREPRINT_SERVER_CAPTCHA_AUTH = config("PREPRINT_SERVER_CAPTCHA_AUTH", default="")

## Google reCaptcha
## with Google's global (public test) keys
## https://developers.google.com/recaptcha/docs/faq#id-like-to-run-automated-tests-with-recaptcha-v2-what-should-i-do
RECAPTCHA_PUBLIC_KEY = config(
    "GOOGLE_RECAPTCHA_PUBLIC_KEY",
    default="6LeIxAcTAAAAAJcZVRqyHh71UMIEGNQ_MXjiZKhI",
)
RECAPTCHA_PRIVATE_KEY = config(
    "GOOGLE_RECAPTCHA_PRIVATE_KEY",
    default="6LeIxAcTAAAAAGG-vFI1TnRWxMZNFuojJ4WifJWe",
)

## DOAJ
DOAJ_API_KEY = config("DOAJ_API_KEY", "")

## Celery scheduled tasks
CELERY_BROKER_URL = config("CELERY_BROKER_URL")
CELERY_RESULT_BACKEND = "django-db"
CELERY_RESULT_EXTENDED = True
CELERY_IMPORTS = ("submissions.tasks", "ethics.tasks")

## Mailchimp
MAILCHIMP_DATABASE_CODE = config("MAILCHIMP_DATABASE_CODE", default="us6")
MAILCHIMP_API_USER = config("MAILCHIMP_API_USER", default="")
MAILCHIMP_API_KEY = config("MAILCHIMP_API_KEY", default="")

## Mailgun
MAILGUN_API_KEY = config("MAILGUN_API_KEY", default="")
MAILGUN_STORED_MESSAGES_RETENTION_DAYS = 3

## Have I Been Pwned
HAVE_I_BEEN_PWNED_TOKEN = config("HAVE_I_BEEN_PWNED_TOKEN", default="")
HAVE_I_BEEN_PWNED_API_KEY = config("HAVE_I_BEEN_PWNED_API_KEY", default="")

## GitLab
GITLAB_ROOT = "SciPost"
GITLAB_URL = "git.scipost.org"
GITLAB_KEY = config("GITLAB_KEY", default="")

## ORCID
ORCID_CLIENT_ID = config("ORCID_CLIENT_ID", default="")
ORCID_CLIENT_SECRET = config("ORCID_CLIENT_SECRET", default="")

## SLACK
SLACK_WEBHOOK_URL_MAILGUN_ALERTS = config(
    "SLACK_WEBHOOK_URL_MAILGUN_ALERTS", default=""
)

## Discourse
DISCOURSE_BASE_URL = "https://disc.scipost.org"
DISCOURSE_SSO_SECRET = config("DISCOURSE_SSO_SECRET", default="")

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
