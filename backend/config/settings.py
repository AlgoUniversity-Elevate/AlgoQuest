"""
Django settings for AlgoUniversity Elevate.
"""

import os
from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-development-key-change-in-production')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'

USE_X_FORWARDED_HOST = True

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
    'storages',
    # Local apps
    'users',
    'cohorts',
    'enrollments',
    'payments',
    'content',
    'batches',
    'curriculum',
    'progress',
    'knowledge_base',
    'security',
    'devices',
    'showcase',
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


CLOUDFLARE_ACCOUNT_ID = os.getenv('CLOUDFLARE_ACCOUNT_ID', '')

CLOUDFLARE_STREAM_API_TOKEN = os.getenv('CLOUDFLARE_STREAM_API_TOKEN', '')
CLOUDFLARE_STREAM_WEBHOOK_SECRET = os.getenv('CLOUDFLARE_STREAM_WEBHOOK_SECRET', '')
CLOUDFLARE_STREAM_CUSTOMER_SUBDOMAIN = os.getenv('CLOUDFLARE_STREAM_CUSTOMER_SUBDOMAIN', '')

CLOUDFLARE_STREAM_SIGNING_KEY_ID = os.getenv('CLOUDFLARE_STREAM_SIGNING_KEY_ID', '')
CLOUDFLARE_STREAM_SIGNING_KEY_PEM = os.getenv('CLOUDFLARE_STREAM_SIGNING_KEY_PEM', '')
CLOUDFLARE_STREAM_SIGNED_URL_TTL_SECONDS = int(os.getenv('CLOUDFLARE_STREAM_SIGNED_URL_TTL_SECONDS', '600'))

# Cloudflare R2 (Pattern A — self-managed ffmpeg/Celery transcode pipeline)
CLOUDFLARE_R2_ACCESS_KEY_ID = os.getenv('CLOUDFLARE_R2_ACCESS_KEY_ID', '')
CLOUDFLARE_R2_SECRET_ACCESS_KEY = os.getenv('CLOUDFLARE_R2_SECRET_ACCESS_KEY', '')
CLOUDFLARE_R2_BUCKET = os.getenv('CLOUDFLARE_R2_BUCKET', '')
CLOUDFLARE_R2_ENDPOINT = os.getenv(
    'CLOUDFLARE_R2_ENDPOINT',
    f'https://{CLOUDFLARE_ACCOUNT_ID}.r2.cloudflarestorage.com' if CLOUDFLARE_ACCOUNT_ID else ''
)

CLOUDFLARE_R2_PUBLIC_CDN_DOMAIN = os.getenv('CLOUDFLARE_R2_PUBLIC_CDN_DOMAIN', '')
CLOUDFLARE_R2_PRESIGNED_URL_TTL_SECONDS = int(os.getenv('CLOUDFLARE_R2_PRESIGNED_URL_TTL_SECONDS', '600'))

STORAGES = {
    # Unchanged — avatars, notes, and any non-video upload keep using local disk exactly as before.
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
    },
}

if CLOUDFLARE_R2_BUCKET and CLOUDFLARE_R2_ACCESS_KEY_ID:
    STORAGES['r2_videos'] = {
        'BACKEND': 'storages.backends.s3.S3Storage',
        'OPTIONS': {
            'bucket_name': CLOUDFLARE_R2_BUCKET,
            'endpoint_url': CLOUDFLARE_R2_ENDPOINT,
            'access_key': CLOUDFLARE_R2_ACCESS_KEY_ID,
            'secret_key': CLOUDFLARE_R2_SECRET_ACCESS_KEY,
            'region_name': 'auto',
            'default_acl': 'private',
            'querystring_auth': True,
            'querystring_expire': CLOUDFLARE_R2_PRESIGNED_URL_TTL_SECONDS,
            'addressing_style': 'virtual',
        },
    }

CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', '')
CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', CELERY_BROKER_URL)
CELERY_TASK_ALWAYS_EAGER = os.getenv('CELERY_TASK_ALWAYS_EAGER', str(not bool(CELERY_BROKER_URL))).lower() == 'true'
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_ACCEPT_CONTENT = ['json']

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# REST Framework configuration
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.AllowAny',
    ),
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
_cors_origins = os.getenv('CORS_ALLOWED_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173')
CORS_ALLOWED_ORIGINS = [origin.strip() for origin in _cors_origins.split(',') if origin.strip()]

CORS_ALLOW_CREDENTIALS = True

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
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'SAMEORIGIN'

# Razorpay Configuration (required for payments)
RAZORPAY_KEY_ID = os.getenv('RAZORPAY_KEY_ID', '')
RAZORPAY_KEY_SECRET = os.getenv('RAZORPAY_KEY_SECRET', '')

# Email Configuration
EMAIL_BACKEND = os.getenv('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = os.getenv('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.getenv('EMAIL_PORT', '587'))
EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS', 'True').lower() == 'true'
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'AlgoElevate <noreply@algoelevate.ai>')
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
DEVICE_SUPPORT_EMAIL = os.getenv('DEVICE_SUPPORT_EMAIL', 'support@algouniversity.com')
DEVICE_TRANSFER_MAX_APPROVED_PER_30_DAYS = int(os.getenv('DEVICE_TRANSFER_MAX_APPROVED_PER_30_DAYS', '2'))
DEVICE_TRANSFER_TICKET_MAX_AGE_SECONDS = int(os.getenv('DEVICE_TRANSFER_TICKET_MAX_AGE_SECONDS', '600'))
# Set to True to disable device-mismatch blocking while still registering/logging
# devices (Phase 3 "shadow mode" of the rollout) — flip to False to enforce.
DEVICE_BINDING_SHADOW_MODE = os.getenv('DEVICE_BINDING_SHADOW_MODE', 'True').lower() == 'true'
