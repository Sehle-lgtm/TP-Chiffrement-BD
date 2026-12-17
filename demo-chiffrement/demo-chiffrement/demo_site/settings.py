"""Configuration Django de la démonstration de chiffrement."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Clé propre à cette démo locale (ne pas réutiliser en production).
SECRET_KEY = "demo-chiffrement-bases-de-donnees-cle-locale-uniquement"
DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

INSTALLED_APPS = [
    "chiffrement",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
]

ROOT_URLCONF = "demo_site.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
    }
]

WSGI_APPLICATION = "demo_site.wsgi.application"

# Base PostgreSQL lancée par docker compose (conteneur demo-db), connexion chiffrée par TLS.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "hopital",
        "USER": "admin",
        "PASSWORD": os.environ.get("DB_PASSWORD", "admin123"),
        "HOST": os.environ.get("DB_HOST", "localhost"),
        "PORT": os.environ.get("DB_PORT", "5432"),
        "OPTIONS": {"sslmode": os.environ.get("DB_SSLMODE", "require")},
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
