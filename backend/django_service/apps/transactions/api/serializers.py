"""Transaction & category serializers (Req §8.9 strict validation)."""

from __future__ import annotations

from typing import Any

from rest_framework import serializers

from apps.accounts.models import Account
from apps.transactions.models import Category, Transaction


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "parent", "depth", "system_category", "created_at"]
        read_only_fields = ["id", "depth", "created_at"]

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        parent = attrs.get("parent")
        if parent is not None and parent.parent_id is not None:
            raise serializers.ValidationError(
                {"parent": "Category nesting cannot exceed 2 levels."}
            )
        return attrs


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = [
            "id",
            "account",
            "amount",
            "currency",
            "category",
            "merchant_name",
            "description",
            "transaction_type",
            "status",
            "reconciliation_status",
            "occurred_at",
            "posted_at",
            "metadata",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "posted_at",
            "reconciliation_status",
            "created_at",
            "updated_at",
        ]


class TransactionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = [
            "account",
            "amount",
            "currency",
            "category",
            "merchant_name",
            "description",
            "transaction_type",
            "occurred_at",
        ]

    def validate_account(self, account: Account) -> Account:
        user = self.context["request"].user
        if account.user_id != user.id:
            raise serializers.ValidationError("Account does not belong to you.")
        return account

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        account = attrs["account"]
        currency = attrs.get("currency", account.currency)
        if currency != account.currency:
            raise serializers.ValidationError(
                {"currency": "Transaction currency must match account currency."}
            )
        attrs["currency"] = currency
        return attrs


class TransactionUpdateSerializer(serializers.Serializer):
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), required=False, allow_null=True
    )
    description = serializers.CharField(required=False, allow_blank=True)
    merchant_name = serializers.CharField(required=False, allow_blank=True)


class CSVImportSerializer(serializers.Serializer):
    account = serializers.PrimaryKeyRelatedField(queryset=Account.objects.all())
    csv = serializers.CharField()
