"""Serializers validate shape only. Invariants (department/site match, sequence uniqueness) live in
`services.py` and the models, and surface as 400 field errors through DRF ValidationError."""

from rest_framework import serializers

from apps.organizations.models import Department, Site, Status

from . import services
from .models import ProductionLine, Workstation


class ProductionLineSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    site = serializers.PrimaryKeyRelatedField(queryset=Site.objects.all(), write_only=True)
    site_id = serializers.UUIDField(read_only=True)
    department = serializers.PrimaryKeyRelatedField(queryset=Department.objects.all(), write_only=True)
    department_id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(max_length=200)
    status = serializers.ChoiceField(choices=Status.choices, required=False)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    def create(self, validated_data):
        return services.create_production_line(self.context["request"].user, **validated_data)


class WorkstationSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    production_line = serializers.PrimaryKeyRelatedField(queryset=ProductionLine.objects.all(), write_only=True)
    production_line_id = serializers.UUIDField(read_only=True)
    site_id = serializers.UUIDField(read_only=True, source="production_line.site_id")
    name = serializers.CharField(max_length=200)
    sequence = serializers.IntegerField(min_value=1)
    status = serializers.ChoiceField(choices=Status.choices, required=False)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    def create(self, validated_data):
        return services.create_workstation(self.context["request"].user, **validated_data)
