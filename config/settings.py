import os
import json

from pathlib import Path
from dotenv import load_dotenv

import dj_database_url
import cloudinary

from django.core.exceptions import ImproperlyConfigured


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


# ==========================================
# ENVIRONMENT HELPERS
# ==========================================

def env_bool(name, default=False):

    value = os.environ.get(name)

    if value is None:
        return default

    return value.strip().lower() in (
        "true",
        "1",
        "yes",
        "on",
    )


def env_json(name, default=None):

    value = os.environ.get(name)

    if not value:

        return {} if default is None else default

    try:

        parsed = json.loads(value)

    except json.JSONDecodeError as exc:

        raise ImproperlyConfigured(
            f"{name} must contain valid JSON."
        ) from exc

    if not isinstance(parsed, dict):

        raise ImproperlyConfigured(
            f"{name} must contain a JSON object."
        )

    return parsed


# ==========================================
# SECURITY
# ==========================================

DEBUG = env_bool("DEBUG", True)

SECRET_KEY = os.environ.get("SECRET_KEY")

if not SECRET_KEY:

    if DEBUG:

        SECRET_KEY = (
            "django-insecure-local-development-only"
        )

    else:

        raise ImproperlyConfigured(
            "SECRET_KEY must be configured in production."
        )


ALLOWED_HOSTS = [
    "127.0.0.1",
    "localhost",
    ".onrender.com",
]

render_hostname = os.environ.get(
    "RENDER_EXTERNAL_HOSTNAME"
)

if render_hostname:

    ALLOWED_HOSTS.append(render_hostname)


SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https",
)


# ==========================================
# ANTHROPIC AI
# ==========================================

ANTHROPIC_API_KEY = os.environ.get(
    "ANTHROPIC_API_KEY"
)

# Existing default model.

ANTHROPIC_MODEL = (
    os.environ.get("ANTHROPIC_MODEL", "").strip()
    or "claude-haiku-5-5"
)


# ==========================================
# SUBSCRIPTION AI MODELS
# ==========================================

ANTHROPIC_FREE_MODEL = (
    os.environ.get(
        "ANTHROPIC_FREE_MODEL",
        "",
    ).strip()
    or ANTHROPIC_MODEL
)

ANTHROPIC_STANDARD_MODEL = (
    os.environ.get(
        "ANTHROPIC_STANDARD_MODEL",
        "",
    ).strip()
    or ANTHROPIC_MODEL
)

ANTHROPIC_PREMIUM_MODEL = (
    os.environ.get(
        "ANTHROPIC_PREMIUM_MODEL",
        "",
    ).strip()
    or ANTHROPIC_MODEL
)


# ==========================================
# AI MODEL PRICING
# ==========================================

# Prices must be expressed in USD
# per one million tokens.
#
# Example structure:
#
# {
#     "model-id": {
#         "input": "3.00",
#         "output": "15.00"
#     }
# }
#
# Example prices are illustrative only.
# Configure actual provider pricing
# through environment variables.

ANTHROPIC_MODEL_PRICING = env_json(
    "ANTHROPIC_MODEL_PRICING",
    {},
)


# ==========================================
# AI COST TRACKING
# ==========================================

AI_COST_USD_TO_NGN = os.environ.get(
    "AI_COST_USD_TO_NGN",
    "",
)

AI_USAGE_LOGGING_ENABLED = env_bool(
    "AI_USAGE_LOGGING_ENABLED",
    True,
)


# ==========================================
# CLOUDINARY
# ==========================================

CLOUDINARY_CLOUD_NAME = os.environ.get(
    "CLOUDINARY_CLOUD_NAME",
    "",
)

CLOUDINARY_API_KEY = os.environ.get(
    "CLOUDINARY_API_KEY",
    "",
)

CLOUDINARY_API_SECRET = os.environ.get(
    "CLOUDINARY_API_SECRET",
    "",
)

CLOUDINARY_IMAGE_FOLDER = "buddies/chat-images"


if (
    CLOUDINARY_CLOUD_NAME
    and CLOUDINARY_API_KEY
    and CLOUDINARY_API_SECRET
):

    cloudinary.config(
        cloud_name=CLOUDINARY_CLOUD_NAME,
        api_key=CLOUDINARY_API_KEY,
        api_secret=CLOUDINARY_API_SECRET,
        secure=True,
    )


# ==========================================
# PAYSTACK
# ==========================================

PAYSTACK_PUBLIC_KEY = os.environ.get(
    "PAYSTACK_PUBLIC_KEY"
)

PAYSTACK_SECRET_KEY = os.environ.get(
    "PAYSTACK_SECRET_KEY"
)

PAYSTACK_BASE_URL = "https://api.paystack.co"

PAYSTACK_CURRENCY = os.environ.get(
    "PAYSTACK_CURRENCY",
    "NGN",
)

PAYSTACK_DISPLAY_CURRENCY = "USD"


# ==========================================
# BUDDIES SUBSCRIPTION PRICING
# ==========================================

PLAN_NGN_PRICES = {
    "standard": 14000,
    "premium": 28000,
}

PLAN_USD_PRICES = {
    "standard": 9.99,
    "premium": 19.99,
}

PLAN_TEST_PRICES = {
    "standard": 14000,
    "premium": 28000,
}

PLAN_DISPLAY_PRICES = {
    "standard": 9.99,
    "premium": 19.99,
}


# ==========================================
# PAYSTACK SUBSCRIPTION PLAN CODES
# ==========================================

PAYSTACK_STANDARD_PLAN_CODE = os.environ.get(
    "PAYSTACK_STANDARD_PLAN_CODE",
    "",
)

PAYSTACK_PREMIUM_PLAN_CODE = os.environ.get(
    "PAYSTACK_PREMIUM_PLAN_CODE",
    "",
)

PAYSTACK_CALLBACK_URL = os.environ.get(
    "PAYSTACK_CALLBACK_URL",
    "",
)

PAYSTACK_WEBHOOK_SECRET = os.environ.get(
    "PAYSTACK_WEBHOOK_SECRET",
    "",
)


# ==========================================
# INSTALLED APPLICATIONS
# ==========================================

INSTALLED_APPS = [

    "django.contrib.admin",

    "django.contrib.auth",

    "django.contrib.contenttypes",

    "django.contrib.sessions",

    "django.contrib.messages",

    "django.contrib.staticfiles",

    "corsheaders",

    "cloudinary",

    "accounts",
]


# ==========================================
# MIDDLEWARE
# ==========================================

MIDDLEWARE = [

    "django.middleware.security.SecurityMiddleware",

    "whitenoise.middleware.WhiteNoiseMiddleware",

    "django.contrib.sessions.middleware.SessionMiddleware",

    "corsheaders.middleware.CorsMiddleware",

    "django.middleware.common.CommonMiddleware",

    "django.middleware.csrf.CsrfViewMiddleware",

    "django.contrib.auth.middleware.AuthenticationMiddleware",

    "django.contrib.messages.middleware.MessageMiddleware",

    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# ==========================================
# URL CONFIGURATION
# ==========================================

ROOT_URLCONF = "config.urls"


# ==========================================
# TEMPLATES
# ==========================================

TEMPLATES = [

    {
        "BACKEND": (
            "django.template.backends.django.DjangoTemplates"
        ),

        "DIRS": [],

        "APP_DIRS": True,

        "OPTIONS": {

            "context_processors": [

                "django.template.context_processors.request",

                "django.contrib.auth.context_processors.auth",

                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


WSGI_APPLICATION = "config.wsgi.application"


# ==========================================
# DATABASE
# ==========================================

DATABASE_URL = os.environ.get(
    "DATABASE_URL"
)

if DATABASE_URL:

    DATABASES = {

        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=600,
            ssl_require=True,
        ),
    }

else:

    DATABASES = {

        "default": {

            "ENGINE": "django.db.backends.sqlite3",

            "NAME": BASE_DIR / "db.sqlite3",
        },
    }


# ==========================================
# PASSWORD VALIDATION
# ==========================================

AUTH_PASSWORD_VALIDATORS = [

    {
        "NAME":
        "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },

    {
        "NAME":
        "django.contrib.auth.password_validation.MinimumLengthValidator",
    },

    {
        "NAME":
        "django.contrib.auth.password_validation.CommonPasswordValidator",
    },

    {
        "NAME":
        "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# ==========================================
# INTERNATIONALIZATION
# ==========================================

LANGUAGE_CODE = "en-us"

TIME_ZONE = "Africa/Lagos"

USE_I18N = True

USE_TZ = True


# ==========================================
# STATIC FILES
# ==========================================

STATIC_URL = "/static/"

STATIC_ROOT = BASE_DIR / "staticfiles"


STORAGES = {

    "default": {

        "BACKEND":
        "django.core.files.storage.FileSystemStorage",
    },

    "staticfiles": {

        "BACKEND":
        "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}


# ==========================================
# EMAIL
# ==========================================

EMAIL_BACKEND = (
    "django.core.mail.backends.console.EmailBackend"
)


# ==========================================
# CORS
# ==========================================

CORS_ALLOWED_ORIGINS = [

    "http://127.0.0.1:5500",

    "http://localhost:5500",

    "https://buddies-theta.vercel.app",
]

CORS_ALLOW_CREDENTIALS = True


# ==========================================
# CSRF
# ==========================================

CSRF_TRUSTED_ORIGINS = [

    "http://127.0.0.1:5500",

    "http://localhost:5500",

    "https://buddies-theta.vercel.app",
]


CSRF_COOKIE_SECURE = not DEBUG

SESSION_COOKIE_SECURE = not DEBUG

CSRF_COOKIE_SAMESITE = (
    "None" if not DEBUG else "Lax"
)

SESSION_COOKIE_SAMESITE = (
    "None" if not DEBUG else "Lax"
)

CSRF_COOKIE_HTTPONLY = False


# ==========================================
# AI USAGE LOGGING
# ==========================================

LOGGING = {

    "version": 1,

    "disable_existing_loggers": False,

    "formatters": {

        "ai_usage": {

            "format": (
                "{asctime} | "
                "{levelname} | "
                "{name} | "
                "{message}"
            ),

            "style": "{",
        },
    },

    "handlers": {

        "ai_console": {

            "class": "logging.StreamHandler",

            "formatter": "ai_usage",

            "level": "INFO",
        },
    },

    "loggers": {

        "buddies.ai_usage": {

            "handlers": ["ai_console"],

            "level": (
                "INFO"
                if AI_USAGE_LOGGING_ENABLED
                else "CRITICAL"
            ),

            "propagate": False,
        },
    },
}


# ==========================================
# DEFAULT PRIMARY KEY
# ==========================================

DEFAULT_AUTO_FIELD = (
    "django.db.models.BigAutoField"
)

# ==========================================
# AI USAGE DATABASE TRACKING
# ==========================================

AI_USAGE_TRACKING_ENABLED = env_bool(
    "AI_USAGE_TRACKING_ENABLED",
    True,
)

# BUDDIES PROMPT CACHING CONFIGURATION

AI_PROMPT_CACHING_ENABLED = env_bool(
    "AI_PROMPT_CACHING_ENABLED",
    False,
)
