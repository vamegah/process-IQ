from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers


class RoleSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()


class UserSiteRoleSerializer(serializers.Serializer):
    site_id = serializers.UUIDField()
    site_name = serializers.CharField(source="site.name")
    role = serializers.CharField(source="role.name")


class MeSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    email = serializers.EmailField()
    full_name = serializers.CharField()
    site_roles = serializers.SerializerMethodField()

    @extend_schema_field(UserSiteRoleSerializer(many=True))
    def get_site_roles(self, user):
        rows = user.site_roles.filter(site__is_active=True).select_related("site", "role")
        rows = rows.order_by("site__name", "role__name")
        return UserSiteRoleSerializer(rows, many=True).data


class UserListSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    email = serializers.EmailField()
    full_name = serializers.CharField()
    is_active = serializers.BooleanField()


class LoginSerializer(serializers.Serializer):
    email = serializers.CharField(max_length=254)
    password = serializers.CharField(max_length=1024, trim_whitespace=False, write_only=True)


class RefreshSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class TokenPairSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()


class AccessTokenSerializer(serializers.Serializer):
    access = serializers.CharField()
