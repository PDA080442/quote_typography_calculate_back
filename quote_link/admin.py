from django.contrib import admin
from .models import QuoteLink


@admin.register(QuoteLink)
class QuoteLinkAdmin(admin.ModelAdmin):
    list_display = ("token", "created_at", "expires_at")
    readonly_fields = ("token", "created_at")
