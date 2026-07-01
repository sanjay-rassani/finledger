from __future__ import annotations

from django.contrib import admin

from apps.transactions.models import Category, Transaction


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "parent", "depth")
    search_fields = ("name",)


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "account",
        "amount",
        "currency",
        "transaction_type",
        "status",
        "occurred_at",
    )
    list_filter = ("transaction_type", "status", "currency")
    search_fields = ("id", "merchant_name", "description")
    readonly_fields = ("created_at", "updated_at", "dedupe_hash")
