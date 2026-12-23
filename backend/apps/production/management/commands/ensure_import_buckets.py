"""Create the import and quarantine buckets if they are missing (task 1.2, ADR-015).
Idempotent. Skips with exit code 0 when the import storages are not S3 storages (tests) or the
S3 settings are not configured (local runs without a storage server).
"""
import boto3
from botocore.client import Config
from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

S3_BACKEND = "storages.backends.s3.S3Storage"
STORAGE_ALIASES = ("import_files", "import_quarantine")
MISSING_CODES = {"404", "NoSuchBucket", "NotFound"}


class Command(BaseCommand):
    help = "Create the import_files and import_quarantine buckets if they do not exist."

    def handle(self, *args, **options):
        configs = []
        for alias in STORAGE_ALIASES:
            storage = settings.STORAGES.get(alias, {})
            if storage.get("BACKEND") != S3_BACKEND:
                self.stdout.write(f"Skipping: storage '{alias}' is not S3-backed.")
                return
            configs.append(storage.get("OPTIONS", {}))
        first = configs[0]
        needed = ("endpoint_url", "access_key", "secret_key")
        if any(not first.get(key) for key in needed) or any(not c.get("bucket_name") for c in configs):
            self.stdout.write("Skipping: S3 settings are not configured.")
            return
        region = first.get("region_name")
        client = boto3.client(
            "s3",
            endpoint_url=first["endpoint_url"],
            aws_access_key_id=first["access_key"],
            aws_secret_access_key=first["secret_key"],
            region_name=region,
            config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
        )
        for options in configs:
            self._ensure(client, options["bucket_name"], region)

    def _ensure(self, client, bucket, region):
        try:
            client.head_bucket(Bucket=bucket)
            self.stdout.write(f"Bucket '{bucket}' already exists.")
            return
        except ClientError as exc:
            if str(exc.response.get("Error", {}).get("Code")) not in MISSING_CODES:
                raise CommandError(f"Cannot check bucket '{bucket}': {exc}") from exc
        except BotoCoreError as exc:
            raise CommandError(f"Cannot reach object storage: {exc}") from exc
        kwargs = {"Bucket": bucket}
        if region and region != "us-east-1":
            kwargs["CreateBucketConfiguration"] = {"LocationConstraint": region}
        try:
            client.create_bucket(**kwargs)
        except (ClientError, BotoCoreError) as exc:
            raise CommandError(f"Cannot create bucket '{bucket}': {exc}") from exc
        self.stdout.write(f"Bucket '{bucket}' created.")
