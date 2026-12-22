import itertools

from apps.accounts.models import User

_counter = itertools.count(1)


def make_user(**overrides):
    n = next(_counter)
    params = {"email": f"user{n}@example.com", "full_name": f"User {n}", "password": "test-pass-12345"}
    params.update(overrides)
    email = params.pop("email")
    password = params.pop("password")
    return User.objects.create_user(email, password, **params)
