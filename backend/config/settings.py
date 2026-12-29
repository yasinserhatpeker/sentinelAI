import os
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

from .origins import public_address
from .proxies import trusted_proxies

BASE_DIR = Path(__file__).resolve().parent.parent

RAW_TELEMETRY_RETENTION_DAYS = max(1, int(os.environ.get("RAW_TELEMETRY_RETENTION_DAYS", "3")))

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
# The dashboard address: used in message links, as the redirect origin of every provider sign-in,
# and as the address sign-in is accepted from (spec configurable-sign-in-origins). It also decides
# whether cookies are Secure (spec debug-off-by-default).
PUBLIC_URL = os.environ.get("SENTINEL_PUBLIC_URL", "http://localhost:5174").rstrip("/")
_PUBLIC_ADDRESS = public_address(PUBLIC_URL)
# Debug pages show routes, tracebacks and settings to anyone who causes an error, so debug is on only
# when asked for, and only on a local address (spec debug-off-by-default).
DEBUG = os.environ.get("SENTINEL_DEBUG", "").lower() == "true"
if DEBUG and not _PUBLIC_ADDRESS.local:
    raise ImproperlyConfigured("SENTINEL_DEBUG=true is allowed only while SENTINEL_PUBLIC_URL is a local address.")
ALLOWED_HOSTS = list(dict.fromkeys(["localhost", "127.0.0.1", "api", "testserver", _PUBLIC_ADDRESS.host]))
if _PUBLIC_ADDRESS.local:
    # A monitored system in its own Compose project reaches this machine's API by this name
    # (spec demo-services-decoupling).
    ALLOWED_HOSTS.append("host.docker.internal")
# Proxies whose X-Forwarded-For names the visitor for the sign-in limits (spec
# client-address-behind-proxy). Empty: every request counts under the address that connected.
TRUSTED_PROXIES = trusted_proxies(os.environ.get("SENTINEL_TRUSTED_PROXIES", ""))

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "sentinel.apps.SentinelConfig",
]

MIDDLEWARE = [
    "sentinel.common.middleware.RequestIdMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "sentinel.common.middleware.SecurityHeadersMiddleware",
]

# Sentinel log lines carry the request's correlation ID; other loggers keep Django's defaults.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "request_id": {"()": "sentinel.common.middleware.RequestIdLogFilter"},
        "callback_query": {"()": "sentinel.common.callback_privacy.CallbackQueryLogFilter"},
    },
    "formatters": {
        "plain": {"format": "%(levelname)s %(name)s %(message)s request_id=%(request_id)s"},
        "server": {"()": "django.utils.log.ServerFormatter", "format": "[{server_time}] {message}", "style": "{"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "filters": ["request_id"], "formatter": "plain"},
        "server": {"class": "logging.StreamHandler", "filters": ["callback_query"], "formatter": "server"},
    },
    "loggers": {
        "sentinel": {"handlers": ["console"], "level": os.environ.get("SENTINEL_LOG_LEVEL", "INFO"), "propagate": False},
        # Django's development server lines, without the one-time code of a sign-in callback.
        "django.server": {"handlers": ["server"], "level": "INFO", "propagate": False},
        # Django logs to the console only in debug by default; keep errors and their tracebacks.
        "django": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["POSTGRES_DB"],
        "USER": os.environ["POSTGRES_USER"],
        "PASSWORD": os.environ["POSTGRES_PASSWORD"],
        "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    }
}

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
MODEL_ARTIFACT_DIR = Path(os.environ.get("MODEL_ARTIFACT_DIR", BASE_DIR / ".model-artifacts"))
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,
        "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
    }
}

CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30
CELERY_TASK_SOFT_TIME_LIMIT = 20
CELERY_BEAT_SCHEDULE = {
    "recover-recent-local-telemetry": {
        "task": "sentinel.tasks.recover_recent_local_telemetry",
        "schedule": 600.0,
    },
    "aggregate-completed-telemetry-minute": {
        "task": "sentinel.tasks.aggregate_completed_telemetry_minute",
        "schedule": 60.0,
    },
    "materialize-completed-telemetry-features": {
        "task": "sentinel.tasks.materialize_completed_telemetry_features",
        "schedule": 300.0,
    },
    "purge-expired-telemetry": {
        "task": "sentinel.tasks.purge_expired_telemetry",
        "schedule": 3600.0,
    },
    "purge-expired-audit-entries": {
        "task": "sentinel.tasks.purge_expired_audit_entries",
        "schedule": 86400.0,
    },
    "purge-expired-session-tokens": {
        "task": "sentinel.tasks.purge_expired_session_tokens",
        "schedule": 86400.0,
    },
    "purge-old-notifications": {
        "task": "sentinel.tasks.purge_old_notifications",
        "schedule": 86400.0,
    },
    "recover-expired-fault-experiments": {
        "task": "sentinel.tasks.recover_expired_fault_experiments",
        "schedule": 30.0,
    },
}

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "EXCEPTION_HANDLER": "sentinel.common.exceptions.demo_exception_handler",
    # JSON only: no endpoint accepts form posts or file uploads (customer data boundary).
    # OTLP views read their protobuf body directly.
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
}
AUTHENTICATION_BACKENDS = ["sentinel.auth.backends.UsernameOrEmailBackend"]
PASSWORD_HASHERS = ["django.contrib.auth.hashers.BCryptSHA256PasswordHasher"]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "sentinel.auth.passwords.PasswordCharactersValidator"},
]
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=10), "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
    "ROTATE_REFRESH_TOKENS": True, "BLACKLIST_AFTER_ROTATION": True,
    "SIGNING_KEY": os.environ["JWT_SIGNING_KEY"], "ISSUER": "sentinelai-local", "AUDIENCE": "sentinelai-local",
}
# Read by Django's CSRF check and by the same-site check of the sign-in endpoints.
CSRF_TRUSTED_ORIGINS = _PUBLIC_ADDRESS.origins
# OTLP/HTTP ingestion from an OpenTelemetry Collector (spec otlp-ingestion). Empty or
# shorter than 32 characters keeps the endpoint disabled (503).
OTLP_INGEST_KEY = os.environ.get("SENTINEL_OTLP_INGEST_KEY", "")
# Signs fault-control requests to the demo system (spec demo-services-decoupling); the demo
# repository holds the same value. Empty or shorter than 32 characters disables experiments.
FAULT_CONTROL_SECRET = os.environ.get("SENTINEL_FAULT_CONTROL_SECRET", "")
# Fault targets must be on the local Docker network or this machine unless explicitly allowed.
FAULT_TARGET_ALLOW_REMOTE = os.environ.get("SENTINEL_FAULT_TARGET_ALLOW_REMOTE", "").lower() == "true"
# Incident notifications (spec incident-notifications). Webhook URLs are encrypted with
# NOTIFICATION_KEY (Fernet; comma-separated for rotation, newest first). Without it no
# channel can be added. NOTIFICATIONS_ENABLED=false stops all sending; the inbox still fills.
NOTIFICATION_KEY = os.environ.get("SENTINEL_NOTIFICATION_KEY", "")
NOTIFICATIONS_ENABLED = os.environ.get("SENTINEL_NOTIFICATIONS_ENABLED", "true").lower() != "false"
# Single sign-on (spec oidc-single-sign-on). Client secrets are encrypted with SSO_KEY (Fernet;
# comma-separated for rotation). Without it SSO can't be configured or used; local sign-in is
# unaffected. ALLOW_PRIVATE_ISSUER lets a local Keycloak be used for testing.
SSO_KEY = os.environ.get("SENTINEL_SSO_KEY", "")
SSO_ALLOW_PRIVATE_ISSUER = os.environ.get("SENTINEL_SSO_ALLOW_PRIVATE_ISSUER", "").lower() == "true"
# Google and GitHub sign-in (spec social-sign-in): client ID and secret of this installation's
# own app at each provider. A provider with either value empty is off.
SOCIAL_PROVIDERS = {
    "google": (os.environ.get("SENTINEL_GOOGLE_CLIENT_ID", ""), os.environ.get("SENTINEL_GOOGLE_CLIENT_SECRET", "")),
    "github": (os.environ.get("SENTINEL_GITHUB_CLIENT_ID", ""), os.environ.get("SENTINEL_GITHUB_CLIENT_SECRET", "")),
}
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = False
# From the configured address, never from the request, so a missing proxy header cannot drop the flag.
# The refresh and sign-in flow cookies read SESSION_COOKIE_SECURE too.
SESSION_COOKIE_SECURE = _PUBLIC_ADDRESS.secure
CSRF_COOKIE_SECURE = _PUBLIC_ADDRESS.secure
if _PUBLIC_ADDRESS.secure:
    # The HTTPS proxy in front must overwrite this header, and port 8000 must not be reachable
    # from outside, or a client could set it.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "same-origin"

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
