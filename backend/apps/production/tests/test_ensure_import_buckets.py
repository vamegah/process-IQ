from io import StringIO
from unittest import mock

import pytest
from botocore.exceptions import ClientError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings

MODULE = "apps.production.management.commands.ensure_import_buckets.boto3"


def _s3(bucket):
    return {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": bucket,
            "endpoint_url": "http://storage.invalid:9000",
            "access_key": "test-access",
            "secret_key": "test-secret",
            "region_name": "us-east-1",
        },
    }


def _storages(**overrides):
    base = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
        "import_files": _s3("imports"),
        "import_quarantine": _s3("quarantine"),
    }
    base.update(overrides)
    return base


def _client_error(code):
    return ClientError({"Error": {"Code": code, "Message": "x"}}, "HeadBucket")


def _run():
    out = StringIO()
    call_command("ensure_import_buckets", stdout=out)
    return out.getvalue()


def test_creates_missing_buckets():
    client = mock.Mock()
    client.head_bucket.side_effect = _client_error("404")
    with override_settings(STORAGES=_storages()), mock.patch(MODULE) as boto:
        boto.client.return_value = client
        output = _run()
    assert [c.kwargs["Bucket"] for c in client.create_bucket.call_args_list] == ["imports", "quarantine"]
    assert "'imports' created" in output and "'quarantine' created" in output


def test_existing_buckets_are_left_alone():
    client = mock.Mock()
    with override_settings(STORAGES=_storages()), mock.patch(MODULE) as boto:
        boto.client.return_value = client
        output = _run()
    client.create_bucket.assert_not_called()
    assert output.count("already exists") == 2


def test_other_errors_fail_the_command():
    client = mock.Mock()
    client.head_bucket.side_effect = _client_error("403")
    with override_settings(STORAGES=_storages()), mock.patch(MODULE) as boto:
        boto.client.return_value = client
        with pytest.raises(CommandError):
            _run()
    client.create_bucket.assert_not_called()


def test_skips_with_in_memory_storage():
    with mock.patch(MODULE) as boto:
        output = _run()
    boto.client.assert_not_called()
    assert "Skipping" in output


def test_skips_when_s3_not_configured():
    unconfigured = {"BACKEND": "storages.backends.s3.S3Storage", "OPTIONS": {"bucket_name": None}}
    storages = _storages(import_files=unconfigured, import_quarantine=unconfigured)
    with override_settings(STORAGES=storages), mock.patch(MODULE) as boto:
        output = _run()
    boto.client.assert_not_called()
    assert "not configured" in output
