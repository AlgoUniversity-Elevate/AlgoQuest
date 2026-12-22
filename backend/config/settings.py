# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""
Django settings for AlgoQuest.
"""

import os
import ssl
import sys
from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: don't run with debug turned on in production!
# DEBUG is off unless explicitly enabled (copy .env.example to .env for local dev).
DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'

# SECURITY WARNING: keep the secret key used in production secret!
# There is no default outside DEBUG: the app refuses to start without one.
SECRET_KEY = os.getenv('SECRET_KEY', '')
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = 'django-insecure-dev-only-key'
    else:
        from django.core.exceptions import ImproperlyConfigured
        raise ImproperlyConfigured(
            'SECRET_KEY is not set. Set the SECRET_KEY environment variable '
            '(or DEBUG=True for local development only).'
        )

# Only enable when running behind a trusted reverse proxy that sets X-Forwarded-Host.
USE_X_FORWARDED_HOST = os.getenv('USE_X_FORWARDED_HOST', 'False').lower() == 'true'

# Allowed hosts - parse from comma-separated env var
ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')
    if host.strip()
]

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Third party apps
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'import_export',
    # Local apps
    'users',
    'cohorts',
    'enrollments',
    'content',
    'batches',
    'curriculum',
    'progress',
    'knowledge_base',
    'security',
    'devices',
    'showcase',
    'ai_gateway',
    'analytics',
    'ctf',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'posthog.integrations.django.PosthogContextMiddleware',
]

ROOT_URLCONF = 'config.urls'

# Disable automatic trailing slash redirect to match frontend API calls
APPEND_SLASH = False

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# Database - Use SQLite for development, PostgreSQL for production
DATABASE_URL = os.getenv('DATABASE_URL', '')

if DATABASE_URL and DATABASE_URL.startswith('postgres'):
    # Parse DATABASE_URL: postgres://user:password@host:port/dbname
    import urllib.parse
    url = urllib.parse.urlparse(DATABASE_URL)
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': url.path[1:],  # Remove leading slash
            'USER': url.username,
            'PASSWORD': url.password,
            'HOST': url.hostname,
            'PORT': url.port or '5432',
            'OPTIONS': {
                'sslmode': 'require',
            } if 'sslmode=require' in DATABASE_URL else {},
        }
    }
else:
    # Default to SQLite for easier local development
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Custom User Model
AUTH_USER_MODEL = 'users.User'

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = os.getenv('STATIC_ROOT', BASE_DIR / 'staticfiles')

# Media files (user-uploaded content)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# REST Framework configuration
_TESTING = 'test' in sys.argv or 'pytest' in sys.modules
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    # Secure by default: every view requires authentication unless it
    # explicitly opts out with @permission_classes([AllowAny]).
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    # Auth/OTP views opt in via config.throttling. Tune via env.
    # Tests share one process-wide cache, so limits are lifted when testing.
    'DEFAULT_THROTTLE_RATES': {
        'auth': os.getenv('THROTTLE_AUTH', '30/min' if not _TESTING else '100000/min'),
        'ai': os.getenv('THROTTLE_AI', '30/hour' if not _TESTING else '100000/hour'),
        'otp': os.getenv('THROTTLE_OTP', '10/min' if not _TESTING else '100000/min'),
    },
}

# JWT Configuration
# Access tokens are short-lived now that refresh is handled by the device-bound
# opaque refresh-token cookie (see `devices` app) — SimpleJWT's own refresh
# token machinery is no longer used at all.
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=int(os.getenv('ACCESS_TOKEN_LIFETIME_MINUTES', '20'))),
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# CORS Configuration
_cors_origins = os.getenv('CORS_ALLOWED_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000')
CORS_ALLOWED_ORIGINS = [origin.strip() for origin in _cors_origins.split(',') if origin.strip()]

CORS_ALLOW_CREDENTIALS = True

from corsheaders.defaults import default_headers  # noqa: E402
CORS_ALLOW_HEADERS = (*default_headers, 'x-posthog-distinct-id', 'x-posthog-session-id')

# CSRF Configuration (for production with HTTPS)
_csrf_origins = os.getenv('CSRF_TRUSTED_ORIGINS', '')
if _csrf_origins:
    CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in _csrf_origins.split(',') if origin.strip()]

# Security settings for production
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = False  # Nginx handles SSL
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_HSTS_SECONDS = int(os.getenv('SECURE_HSTS_SECONDS', '31536000'))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_REFERRER_POLICY = 'same-origin'
    X_FRAME_OPTIONS = 'SAMEORIGIN'

# Email Configuration
EMAIL_BACKEND = os.getenv('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = os.getenv('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.getenv('EMAIL_PORT', '587'))
EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS', 'True').lower() == 'true'
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'AlgoQuest <noreply@example.com>')
FRONTEND_URL = os.getenv('FRONTEND_URL', 'http://localhost:5173')

# Dedicated mailbox for OTP login emails (falls back to the main email
# account above if not set, so dev/console backend keeps working untouched).
OTP_EMAIL_HOST = os.getenv('OTP_EMAIL_HOST', EMAIL_HOST)
OTP_EMAIL_PORT = int(os.getenv('OTP_EMAIL_PORT', str(EMAIL_PORT)))
OTP_EMAIL_USE_TLS = os.getenv('OTP_EMAIL_USE_TLS', str(EMAIL_USE_TLS)).lower() == 'true'
OTP_EMAIL_HOST_USER = os.getenv('OTP_EMAIL_HOST_USER', EMAIL_HOST_USER)
OTP_EMAIL_HOST_PASSWORD = os.getenv('OTP_EMAIL_HOST_PASSWORD', EMAIL_HOST_PASSWORD)
OTP_FROM_EMAIL = os.getenv('OTP_FROM_EMAIL', DEFAULT_FROM_EMAIL)

# OTP login settings
OTP_LENGTH = int(os.getenv('OTP_LENGTH', '6'))
OTP_EXPIRY_MINUTES = int(os.getenv('OTP_EXPIRY_MINUTES', '5'))
OTP_MAX_ATTEMPTS = int(os.getenv('OTP_MAX_ATTEMPTS', '5'))
OTP_RESEND_COOLDOWN_SECONDS = int(os.getenv('OTP_RESEND_COOLDOWN_SECONDS', '60'))
OTP_MAX_REQUESTS_PER_HOUR = int(os.getenv('OTP_MAX_REQUESTS_PER_HOUR', '5'))

SECURITY_ADMIN_EMAILS = [
    e.strip() for e in os.getenv('SECURITY_ADMIN_EMAILS', '').split(',') if e.strip()
]

# Device binding (single-device account login) settings
DEVICE_REFRESH_TOKEN_LIFETIME = timedelta(days=int(os.getenv('REFRESH_TOKEN_LIFETIME_DAYS', '30')))
DEVICE_REFRESH_COOKIE_NAME = os.getenv('DEVICE_REFRESH_COOKIE_NAME', 'refresh_token')
# Secure cookies are rejected by browsers over plain http://localhost, so this is
# tied to DEBUG the same way SESSION_COOKIE_SECURE/CSRF_COOKIE_SECURE are above.
DEVICE_REFRESH_COOKIE_SECURE = not DEBUG
DEVICE_REFRESH_COOKIE_SAMESITE = os.getenv('DEVICE_REFRESH_COOKIE_SAMESITE', 'Strict')
DEVICE_SUPPORT_EMAIL = os.getenv('DEVICE_SUPPORT_EMAIL', 'support@example.com')
DEVICE_TRANSFER_MAX_APPROVED_PER_30_DAYS = int(os.getenv('DEVICE_TRANSFER_MAX_APPROVED_PER_30_DAYS', '2'))
DEVICE_TRANSFER_TICKET_MAX_AGE_SECONDS = int(os.getenv('DEVICE_TRANSFER_TICKET_MAX_AGE_SECONDS', '600'))
# Set to True to disable device-mismatch blocking while still registering/logging
# devices (Phase 3 "shadow mode" of the rollout) — flip to False to enforce.
DEVICE_BINDING_SHADOW_MODE = os.getenv('DEVICE_BINDING_SHADOW_MODE', 'True').lower() == 'true'

NVIDIA_NIM_API_KEYS = [
    key.strip() for key in os.getenv('NVIDIA_NIM_API_KEYS', '').split(',') if key.strip()
]
NVIDIA_NIM_BASE_URL = os.getenv('NVIDIA_NIM_BASE_URL', 'https://integrate.api.nvidia.com/v1')
NVIDIA_NIM_DEFAULT_MODEL = os.getenv('NVIDIA_NIM_DEFAULT_MODEL', 'meta/llama-3.1-70b-instruct')

NVIDIA_NIM_CONNECT_TIMEOUT_SECONDS = int(os.getenv('NVIDIA_NIM_CONNECT_TIMEOUT_SECONDS', '10'))
NVIDIA_NIM_REQUEST_TIMEOUT_SECONDS = int(os.getenv('NVIDIA_NIM_REQUEST_TIMEOUT_SECONDS', '60'))
NVIDIA_NIM_TOTAL_TIMEOUT_SECONDS = int(os.getenv('NVIDIA_NIM_TOTAL_TIMEOUT_SECONDS', '90'))
NVIDIA_NIM_MAX_TOKENS = int(os.getenv('NVIDIA_NIM_MAX_TOKENS', '2048'))

NVIDIA_NIM_KEY_COOLDOWN_SECONDS = int(os.getenv('NVIDIA_NIM_KEY_COOLDOWN_SECONDS', '60'))
NVIDIA_NIM_KEY_COOLDOWN_SECONDS_AUTH_FAILURE = int(
    os.getenv('NVIDIA_NIM_KEY_COOLDOWN_SECONDS_AUTH_FAILURE', '3600')
)
GROQ_API_KEYS = [
    key.strip() for key in os.getenv('GROQ_API_KEYS', '').split(',') if key.strip()
]
GROQ_BASE_URL = os.getenv('GROQ_BASE_URL', 'https://api.groq.com/openai/v1')
GROQ_DEFAULT_MODEL = os.getenv('GROQ_DEFAULT_MODEL', 'openai/gpt-oss-120b')

GROQ_CONNECT_TIMEOUT_SECONDS = int(os.getenv('GROQ_CONNECT_TIMEOUT_SECONDS', '10'))
GROQ_REQUEST_TIMEOUT_SECONDS = int(os.getenv('GROQ_REQUEST_TIMEOUT_SECONDS', '60'))
GROQ_TOTAL_TIMEOUT_SECONDS = int(os.getenv('GROQ_TOTAL_TIMEOUT_SECONDS', '90'))
GROQ_MAX_TOKENS = int(os.getenv('GROQ_MAX_TOKENS', '2048'))

GROQ_KEY_COOLDOWN_SECONDS = int(os.getenv('GROQ_KEY_COOLDOWN_SECONDS', '60'))
GROQ_KEY_COOLDOWN_SECONDS_AUTH_FAILURE = int(
    os.getenv('GROQ_KEY_COOLDOWN_SECONDS_AUTH_FAILURE', '3600')
)

POSTHOG_API_KEY = os.getenv('POSTHOG_API_KEY', '')
POSTHOG_HOST = os.getenv('POSTHOG_HOST', 'https://us.i.posthog.com')
POSTHOG_ENABLED = bool(POSTHOG_API_KEY) and 'test' not in sys.argv
POSTHOG_DEBUG = os.getenv('POSTHOG_DEBUG', 'False').lower() == 'true'
POSTHOG_IDENTIFY_PII = os.getenv('POSTHOG_IDENTIFY_PII', 'False').lower() == 'true'
POSTHOG_MW_CAPTURE_EXCEPTIONS = POSTHOG_ENABLED


def POSTHOG_MW_TAG_MAP(tags):
    tags.pop('email', None)
    return tags


# Redis / Shared Cache Configuration
REDIS_URL = os.getenv('REDIS_URL', '')
REDIS_SSL_CERT_REQS = os.getenv('REDIS_SSL_CERT_REQS', 'CERT_REQUIRED').upper()
_REDIS_SSL_OPTS = {
    'ssl_cert_reqs': getattr(ssl, REDIS_SSL_CERT_REQS, ssl.CERT_REQUIRED),
} if REDIS_URL.startswith('rediss://') else {}

if REDIS_URL and not _TESTING:
    _cache_cfg = {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': REDIS_URL,
        'TIMEOUT': int(os.getenv('CACHE_DEFAULT_TIMEOUT', '300')),
    }
    if _REDIS_SSL_OPTS:
        _cache_cfg['OPTIONS'] = dict(_REDIS_SSL_OPTS)
    CACHES = {'default': _cache_cfg}
else:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'algoquest-local',
        }
    }

# Celery / Background Job Configuration
CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL') or REDIS_URL or 'redis://localhost:6379/0'
CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND') or REDIS_URL or 'redis://localhost:6379/0'
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_BROKER_TRANSPORT_OPTIONS = {'visibility_timeout': 3600}
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_ACKS_LATE = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_TASK_SOFT_TIME_LIMIT = int(os.getenv('CELERY_TASK_SOFT_TIME_LIMIT', '240'))
CELERY_TASK_TIME_LIMIT = int(os.getenv('CELERY_TASK_TIME_LIMIT', '300'))
CELERY_RESULT_EXPIRES = int(os.getenv('CELERY_RESULT_EXPIRES', '3600'))
CELERY_TASK_DEFAULT_QUEUE = 'default'
CELERY_TASK_ROUTES = {
    'users.tasks.*': {'queue': 'emails'},
    'security.tasks.*': {'queue': 'emails'},
    'curriculum.tasks.generate_*': {'queue': 'ai'},
    'curriculum.tasks.extract_video_duration_task': {'queue': 'media'},
    'curriculum.tasks.sync_lesson_duration_task': {'queue': 'media'},
    'batches.tasks.*': {'queue': 'imports'},
    'analytics.tasks.*': {'queue': 'default'},
}
if CELERY_BROKER_URL.startswith('rediss://'):
    CELERY_BROKER_USE_SSL = _REDIS_SSL_OPTS or {'ssl_cert_reqs': ssl.CERT_REQUIRED}
if CELERY_RESULT_BACKEND.startswith('rediss://'):
    CELERY_REDIS_BACKEND_USE_SSL = _REDIS_SSL_OPTS or {'ssl_cert_reqs': ssl.CERT_REQUIRED}

CELERY_TASK_ALWAYS_EAGER = (
    os.getenv('CELERY_TASK_ALWAYS_EAGER', 'True' if _TESTING else 'False').lower() == 'true'
)
CELERY_TASK_EAGER_PROPAGATES = (
    os.getenv('CELERY_TASK_EAGER_PROPAGATES', 'False').lower() == 'true'
)
TASK_STATUS_TTL_SECONDS = int(os.getenv('TASK_STATUS_TTL_SECONDS', '3600'))

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{asctime} {levelname} {name} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': os.getenv('DJANGO_LOG_LEVEL', 'INFO'),
            'propagate': False,
        },
        'ai_gateway': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'celery': {
            'handlers': ['console'],
            'level': os.getenv('CELERY_LOG_LEVEL', 'INFO'),
            'propagate': False,
        },
        'dead_letter': {
            'handlers': ['console'],
            'level': 'ERROR',
            'propagate': False,
        },
    },
}
