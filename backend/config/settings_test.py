"""Settings for the test suite (used by pytest.ini).

The values set here are test-only placeholders, not secrets. They apply only when the
variable is not already set, so a real environment still takes precedence.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load the repo-root .env first so real local values win over the placeholders below.
load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env", override=False)

os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-insecure-key-not-a-secret")
os.environ.setdefault("DB_NAME", "processiq_test")
os.environ.setdefault("DB_USER", "processiq")
os.environ.setdefault("DB_HOST", "localhost")
os.environ.setdefault("DB_PASSWORD", "test-only-placeholder")

from .settings import *  # noqa: E402,F401,F403

# No S3 server or ClamAV in tests. FakeScanner is created in task 1.3; it is only named here.
STORAGES = {
    **STORAGES,
    "import_files": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    "import_quarantine": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
}
IMPORT_SCANNER_CLASS = "apps.production.ingestion.testing.FakeScanner"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
