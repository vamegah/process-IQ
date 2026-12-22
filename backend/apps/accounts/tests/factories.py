import itertools
import secrets

from apps.accounts.models import User

_counter = itertools.count(1)


def make_user_site_role(user, site, role_name):
    from apps.accounts.models import Role, UserSiteRole

    return UserSiteRole.objects.create(user=user, site=site, role=Role.objects.get(name=role_name))


def random_password():
    return secrets.token_urlsafe(16)


def make_user(**overrides):
    n = next(_counter)
    params = {"email": f"user{n}@example.com", "full_name": f"User {n}", "password": random_password()}
    params.update(overrides)
    email = params.pop("email")
    password = params.pop("password")
    return User.objects.create_user(email, password, **params)
