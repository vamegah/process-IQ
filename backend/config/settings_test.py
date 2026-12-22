"""Settings for the test suite (used by pytest.ini).

The values set here are test-only placeholders, not secrets. They apply only when the
variable is not already set, so a real environment still takes precedence.
"""

import os

os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-insecure-key-not-a-secret")
os.environ.setdefault("DB_NAME", "processiq_test")
os.environ.setdefault("DB_USER", "processiq")
os.environ.setdefault("DB_PASSWORD", "test-only-placeholder")

from .settings import *  # noqa: E402,F401,F403

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
