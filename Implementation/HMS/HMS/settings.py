import os
from pathlib import Path
from dotenv import load_dotenv

# بنحدد المسار الرئيسي للمشروع وبنحمل متغيرات البيئة من ملف .env
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env')

# مفتاح الأمان السري بيتقرأ من .env ومش بيتحط ثابت في الكود
SECRET_KEY = os.getenv('SECRET_KEY', 'hms-fallback-insecure-key-for-dev-only')

# وضع التطوير بيتحكم فيه متغير DEBUG في .env (لازم يكون False في الإنتاج)
DEBUG = os.getenv('DEBUG', 'False').lower() in ('true', '1', 'yes')

# أسماء النطاقات المسموح بيها
ALLOWED_HOSTS = [h.strip() for h in os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',') if h.strip()]

# التطبيقات المشغلة في المشروع (كل موديول في App لوحده حسب NFR-24)
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # تطبيقات نظام الفندق HMS
    'accounts',
    'rooms',
    'reservations',
    'billing',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',  # حماية CSRF على كل الفورمات
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'HMS.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        # مجلد القوالب المشتركة زي base.html وصفحات الأخطاء
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                # حقن إعدادات الفندق العامة في كل الصفحات
                'rooms.context_processors.hotel_settings',
            ],
        },
    },
]

WSGI_APPLICATION = 'HMS.wsgi.application'

# إعدادات قاعدة البيانات: MySQL/MariaDB عبر .env (مع دعم SQLite لو DB_ENGINE=sqlite3)
DB_ENGINE = os.getenv('DB_ENGINE', 'mysql').lower()
if DB_ENGINE == 'sqlite3':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': os.getenv('DB_NAME', 'hms_db'),
            'USER': os.getenv('DB_USER', 'root'),
            'PASSWORD': os.getenv('DB_PASSWORD', ''),
            'HOST': os.getenv('DB_HOST', '127.0.0.1'),
            'PORT': os.getenv('DB_PORT', '3306'),
            'OPTIONS': {
                # وضع صارم في MySQL لضمان سلامة البيانات والـ Transactions
                'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
                'charset': 'utf8mb4',
            },
        }
    }

# استخدام موديل المستخدم المخصص للأدوار (Guest / Receptionist / Admin)
AUTH_USER_MODEL = 'accounts.User'

# قواعد التحقق من قوة كلمة المرور
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# اللغة والمنطقة الزمنية: القاهرة (مهمة جداً لحساب موعد التشيك إن والغرامة BR-7 و BR-10)
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Cairo'
USE_I18N = True
USE_TZ = True

# مسارات الملفات الثابتة (CSS/JS/صور) وملفات الميديا
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# إعدادات الأمان للجلسات والكوكيز (NFR-15)
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
LOGIN_URL = 'login_page'

# تسجيل الأخطاء في ملف logs/hms.log (NFR-10)
LOGS_DIR = BASE_DIR / 'logs'
LOGS_DIR.mkdir(exist_ok=True)
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {name}: {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'ERROR',
            'class': 'logging.FileHandler',
            'filename': LOGS_DIR / 'hms.log',
            'formatter': 'verbose',
            'encoding': 'utf-8',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'ERROR',
            'propagate': True,
        },
    },
}
