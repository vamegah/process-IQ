import uuid

from django.db import models

from config.common.models import TimeStampedModel


def test_timestamped_model_is_abstract():
    assert TimeStampedModel._meta.abstract is True


def test_id_is_uuid_primary_key_not_editable():
    field = TimeStampedModel._meta.get_field("id")
    assert isinstance(field, models.UUIDField)
    assert field.primary_key is True
    assert field.editable is False
    assert field.default is uuid.uuid4


def test_timestamps_are_auto_set():
    created = TimeStampedModel._meta.get_field("created_at")
    updated = TimeStampedModel._meta.get_field("updated_at")
    assert isinstance(created, models.DateTimeField) and created.auto_now_add is True
    assert isinstance(updated, models.DateTimeField) and updated.auto_now is True


def test_settings_store_utc(settings):
    assert settings.USE_TZ is True
    assert settings.TIME_ZONE == "UTC"
