from django.contrib import admin
from .models import Registration, Workshop


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'phone', 'roll_no', 'year', 'code')
    search_fields = ('name', 'email', 'roll_no', 'code')
    list_filter = ('year',)


@admin.register(Workshop)
class WorkshopAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "total_seats",
        "available_seats",
        "registered_count",
        "is_open",
    )

    list_editable = (
        "available_seats",
        "is_open",
    )
    def save_model(self, request, obj, form, change):
        if obj.is_active:
            Workshop.objects.exclude(pk=obj.pk).update(is_active=False)
        super().save_model(request, obj, form, change)

    def registered_count(self, obj):
        return obj.total_seats - obj.available_seats

    registered_count.short_description = "Registered"