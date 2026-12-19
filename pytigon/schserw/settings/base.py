import os
import sys

from pytigon_lib.schtools.env import get_environ
from pytigon_lib.schtools.main_paths import get_main_paths, get_prj_name

paths = get_main_paths()

SERW_PATH = paths["SERW_PATH"]
DATA_PATH = paths["DATA_PATH"]
LOG_PATH = paths["LOG_PATH"]
TEMP_PATH = paths["TEMP_PATH"]
PRJ_PATH = paths["PRJ_PATH"]
PRJ_PATH_ALT = paths["PRJ_PATH_ALT"]
STATIC_ROOT = paths["STATIC_PATH"]
STATICFILES_DIRS = paths["STATICFILES_DIRS"]
ROOT_PATH = paths["ROOT_PATH"]

BASE_PRJ_NAME = get_prj_name()

if not BASE_PRJ_NAME:
    BASE_PRJ_NAME = "_schall"

ENV = get_environ(os.path.join(PRJ_PATH, BASE_PRJ_NAME))

GEN_TIME = "0000.00.00 00:00:00"
USE_TZ = True
DATE_INPUT_FORMATS = [
    "%Y-%m-%d",
]
COMMANDS_IN_DEBUG_MODE = [
    "changepassword",
    "createsuperuser",
    "compilemessages",
    "makemessages",
    "makemigrations",
    "migrate",
    "optimizemigration",
    "showmigrations",
    "sqlmigrate",
    "runserver",
    "compiletemplates",
    "makeallmigrations",
    "upgradelocallibs",
]

if (
    (
        sys.argv
        and (
            (
                sys.argv[0].endswith("manage.py")
                and (len(sys.argv) < 2 or sys.argv[1] in COMMANDS_IN_DEBUG_MODE)
            )
            or "--dev" in sys.argv
            or "manage_" in sys.argv[0]
        )
    )
    or ENV("PYTIGON_DEBUG")
    or ENV("DEBUG")
):
    DEBUG = True
    DB_DEBUG = True
    PRODUCTION_VERSION = False
else:
    DEBUG = False
    DB_DEBUG = False
    PRODUCTION_VERSION = True

LICENSE = ENV("LICENSE")

if sys.argv and (sys.argv[0].endswith("pytigon") or sys.argv[0].endswith("ptig")):
    PRODUCTION_VERSION = False

PUBLIC = True if ENV("PUBLIC") else False

# The bootstrap administrator is a documented default, not a secret: a local
# desktop installation must be usable without a login, and an application
# package brings data owned by this known account. Security is therefore
# enforced at the network boundary (see pytigon.schserw.schsys.default_admin):
# a production web server must change this password and is warned loudly if it
# does not.
DEFAULT_ADMIN_USERNAME = ENV("AUTOUSERNAME")
DEFAULT_ADMIN_PASSWORD = ENV("AUTOPASSWORD")
PYTIGON_STRICT_DEFAULT_ADMIN = True if ENV("PYTIGON_STRICT_DEFAULT_ADMIN") else False
FORCE_PASSWORD_CHANGE_IN_PRODUCTION = True if ENV("FORCE_PASSWORD_CHANGE_IN_PRODUCTION") else False

# Applications whose forms always require a staff user (installing a .ptig
# package executes its installer; the builder clones repositories and restarts
# the server). Extend with a comma-separated STAFF_ONLY_APPS environment value.
STAFF_ONLY_APPS = tuple(
    item.strip()
    for item in ENV("STAFF_ONLY_APPS", default="schinstall,schbuilder").split(",")
    if item.strip()
)

# Applications that are tools rather than end-user features and therefore need
# an authenticated user (the file manager exposes the whole VFS, including the
# project and data directories). Relaxed when the site is PUBLIC. Extend with a
# comma-separated LOGIN_ONLY_APPS environment value.
LOGIN_ONLY_APPS = tuple(
    item.strip()
    for item in ENV("LOGIN_ONLY_APPS", default="schcommander").split(",")
    if item.strip()
)

# --- WebSocket authorisation -------------------------------------------
# Consumers live in the generated projects and cannot be edited there, so the
# guard is applied in schserw/routing.py while the routes are being built.
# Every WebSocket needs an authenticated user; the ones below additionally
# need a staff user (interactive shell, `manage.py`, server control, task and
# AI connectors), even on a PUBLIC site.
WEBSOCKET_REQUIRE_AUTH = True if ENV("WEBSOCKET_REQUIRE_AUTH") else False
WEBSOCKET_STAFF_ONLY = tuple(
    item.strip()
    for item in ENV(
        "WEBSOCKET_STAFF_ONLY",
        default=("schcommander/,schbuilder/,schtasks/,schai/,schserverless/,schremote/"),
    ).split(",")
    if item.strip()
)
# Endpoints that stay anonymous even when the site is not PUBLIC.
WEBSOCKET_PUBLIC_PATHS = tuple(
    item.strip() for item in ENV("WEBSOCKET_PUBLIC_PATHS", default="").split(",") if item.strip()
)

SHOW_LOGIN_WIN = True

if ENV("SCRIPT_MODE"):
    SCRIPT_MODE = True
    cwd = os.path.abspath(os.getcwd())
    STATIC_ROOT = os.path.join(cwd, "static")
else:
    SCRIPT_MODE = False

PYTIGON_PATH = paths["PYTIGON_PATH"]
PLATFORM_TYPE = paths["PLATFORM_TYPE"]

DATABASES = {}
ADMINS = []
MANAGERS = ADMINS

TIME_ZONE = ENV("TIME_ZONE", default="Europe/Warsaw")
LANGUAGE_CODE = ENV("LANGUAGE_CODE", default="pl")
USE_I18N = True
SITE_ID = 1
LANGUAGES = [
    ("en", "English"),
    ("pl", "Polish"),
]
LOGIN_REDIRECT_URL = "/"

EXECUTE_DB_CODE = "import" if DEBUG else "exec_and_cache"
EXECUTE_DB_CODE_CACHE_TIMEOUT = 900

# Lifetime (seconds) of the messages cached by
# pytigon.schserw.schsys.cache_message_storage.CacheStorage.
MESSAGE_STORAGE_TTL = ENV.int("MESSAGE_STORAGE_TTL", default=60 * 60 * 24)

BASE_URL = "http://127.0.0.1:81"

URL_ROOT_FOLDER = ""
URL_ROOT_PREFIX = "/"

STATIC_URL = "static/"
MEDIA_URL = "site_media/"
MEDIA_URL_PROTECTED = "site_media_protected/"
UPLOAD_URL = "site_media/upload/"
UPLOAD_URL_PROTECTED = "site_media_protected/upload/"
DOC_URL = "site_media/doc/"
DOC_URL_PROTECTED = "site_media_protected/doc/"

APPEND_SLASH = False

MEDIA_ROOT = os.path.join(os.path.join(DATA_PATH, BASE_PRJ_NAME), "media")
MEDIA_ROOT_PROTECTED = os.path.join(os.path.join(DATA_PATH, BASE_PRJ_NAME), "media_protected")
UPLOAD_PATH = os.path.join(MEDIA_ROOT, "upload")
UPLOAD_PATH_PROTECTED = os.path.join(MEDIA_ROOT_PROTECTED, "upload")
DOC_PATH = os.path.join(MEDIA_ROOT, "doc")
DOC_PATH_PROTECTED = os.path.join(MEDIA_ROOT_PROTECTED, "doc")


SECRET_KEY = ENV("SECRET_KEY")
if not SECRET_KEY:
    if (not PRODUCTION_VERSION) or DEBUG or ENV("EMBEDED_DJANGO_SERVER"):
        from django.core.management.utils import get_random_secret_key

        SECRET_KEY = get_random_secret_key()
    else:
        raise ValueError(
            "SECRET_KEY must be set in production. Set the SECRET_KEY environment variable."
        )

GRAPHQL = True if ENV("GRAPHQL") else False

MCP_SERVER = True if ENV("MCP_SERVER") else False

MCP_SERVER_PRV = True if ENV("MCP_SERVER_PRV") else False

REST = True if ENV("REST") or MCP_SERVER else False

RULES_ENABLED = True if ENV("RULES_ENABLED") else False

MAILER = True if ENV("MAILER") else False

ALLAUTH = True if ENV("ALLAUTH") else False

COMPRESS_ENABLED = True if ENV("COMPRESS_ENABLED") else False

PWA = True if ENV("PWA") else False

__all__ = [
    "ENV",
    "BASE_PRJ_NAME",
    "GEN_TIME",
    "USE_TZ",
    "DATE_INPUT_FORMATS",
    "DEBUG",
    "DB_DEBUG",
    "PRODUCTION_VERSION",
    "LICENSE",
    "PUBLIC",
    "SHOW_LOGIN_WIN",
    "DEFAULT_ADMIN_USERNAME",
    "DEFAULT_ADMIN_PASSWORD",
    "PYTIGON_STRICT_DEFAULT_ADMIN",
    "FORCE_PASSWORD_CHANGE_IN_PRODUCTION",
    "STAFF_ONLY_APPS",
    "LOGIN_ONLY_APPS",
    "WEBSOCKET_REQUIRE_AUTH",
    "WEBSOCKET_STAFF_ONLY",
    "WEBSOCKET_PUBLIC_PATHS",
    "SERW_PATH",
    "DATA_PATH",
    "LOG_PATH",
    "TEMP_PATH",
    "PRJ_PATH",
    "PRJ_PATH_ALT",
    "STATIC_ROOT",
    "STATICFILES_DIRS",
    "ROOT_PATH",
    "SCRIPT_MODE",
    "PYTIGON_PATH",
    "PLATFORM_TYPE",
    "DATABASES",
    "ADMINS",
    "MANAGERS",
    "TIME_ZONE",
    "LANGUAGE_CODE",
    "USE_I18N",
    "SITE_ID",
    "LANGUAGES",
    "LOGIN_REDIRECT_URL",
    "EXECUTE_DB_CODE",
    "EXECUTE_DB_CODE_CACHE_TIMEOUT",
    "MESSAGE_STORAGE_TTL",
    "BASE_URL",
    "URL_ROOT_FOLDER",
    "URL_ROOT_PREFIX",
    "STATIC_URL",
    "MEDIA_URL",
    "MEDIA_URL_PROTECTED",
    "UPLOAD_URL",
    "UPLOAD_URL_PROTECTED",
    "DOC_URL",
    "DOC_URL_PROTECTED",
    "APPEND_SLASH",
    "MEDIA_ROOT",
    "MEDIA_ROOT_PROTECTED",
    "UPLOAD_PATH",
    "UPLOAD_PATH_PROTECTED",
    "DOC_PATH",
    "DOC_PATH_PROTECTED",
    "SECRET_KEY",
    "GRAPHQL",
    "REST",
    "MCP_SERVER",
    "MCP_SERVER_PRV",
    "RULES_ENABLED",
    "MAILER",
    "ALLAUTH",
    "COMPRESS_ENABLED",
    "PWA",
]
