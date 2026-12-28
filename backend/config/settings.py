# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""
Django settings for AlgoQuest.
"""

import os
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
    'rag',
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
        'ctf.authentication.CTFTokenAuthentication',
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

# CTF service (separate deployment). It trusts tokens signed with this shared
# secret; keep it different from SECRET_KEY. Empty outside DEBUG = CTF sign-in off.
CTF_JWT_SECRET = os.getenv('CTF_JWT_SECRET', '') or (
    'dev-only-ctf-jwt-secret-do-not-use-in-production' if DEBUG else ''
)
CTF_TOKEN_LIFETIME_SECONDS = int(os.getenv('CTF_TOKEN_LIFETIME_SECONDS', '300'))

# Arpanet wargame container. ARPANET_HOST is the public hostname players SSH into;
# ARPANET_SECRET must match the secret the Docker image was built with.
ARPANET_HOST = os.getenv('ARPANET_HOST', 'localhost')
ARPANET_SECRET = os.getenv('ARPANET_SECRET', '')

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

# RAG & Embeddings configuration (Issue #316)
# Defaults to NVIDIA NIM's OpenAI-compatible /embeddings endpoint using
# NVIDIA_NIM_API_KEYS, or a dedicated RAG_EMBEDDING_API_KEYS if provided.
# Set RAG_EMBEDDING_BACKEND=local for deterministic offline hashing vectors
# (used automatically during pytest runs when no external calls should be made).
RAG_EMBEDDING_BACKEND = os.getenv(
    'RAG_EMBEDDING_BACKEND',
    'local' if _TESTING else 'auto',
)
RAG_EMBEDDING_API_KEYS = [
    key.strip() for key in os.getenv('RAG_EMBEDDING_API_KEYS', '').split(',') if key.strip()
] or NVIDIA_NIM_API_KEYS
RAG_EMBEDDING_BASE_URL = os.getenv('RAG_EMBEDDING_BASE_URL', NVIDIA_NIM_BASE_URL)
RAG_EMBEDDING_MODEL = os.getenv('RAG_EMBEDDING_MODEL', 'nvidia/nv-embedqa-e5-v5')
RAG_EMBEDDING_DIMENSION = int(os.getenv('RAG_EMBEDDING_DIMENSION', '1024'))
RAG_MIN_SIMILARITY_THRESHOLD = float(os.getenv('RAG_MIN_SIMILARITY_THRESHOLD', '0.28'))
RAG_TOP_K = int(os.getenv('RAG_TOP_K', '6'))

POSTHOG_API_KEY = os.getenv('POSTHOG_API_KEY', '')
POSTHOG_HOST = os.getenv('POSTHOG_HOST', 'https://us.i.posthog.com')
POSTHOG_ENABLED = bool(POSTHOG_API_KEY) and 'test' not in sys.argv
POSTHOG_DEBUG = os.getenv('POSTHOG_DEBUG', 'False').lower() == 'true'
POSTHOG_IDENTIFY_PII = os.getenv('POSTHOG_IDENTIFY_PII', 'False').lower() == 'true'
POSTHOG_MW_CAPTURE_EXCEPTIONS = POSTHOG_ENABLED


def POSTHOG_MW_TAG_MAP(tags):
    tags.pop('email', None)
    return tags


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
    },
}
