from django.contrib import admin

from .models import ProductionLine, Workstation


@admin.register(ProductionLine)
class ProductionLineAdmin(admin.ModelAdmin):
    list_display = ("name", "site", "department", "status")


@admin.register(Workstation)
class WorkstationAdmin(admin.ModelAdmin):
    list_display = ("name", "production_line", "sequence", "status")
