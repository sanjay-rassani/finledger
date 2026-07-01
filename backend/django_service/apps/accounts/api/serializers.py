"""Account serializers (Req §8.9 strict validation)."""

from __future__ import annotations

from typing import Any

from rest_framework import serializers

from apps.accounts.models import Account
from apps.common.currencies import validate_currency
from apps.ledger.services import get_balance


class MoneySerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=19, decimal_places=4)
    currency = serializers.CharField()


class AccountSerializer(serializers.ModelSerializer):
    balance = serializers.SerializerMethodField()

    class Meta:
        model = Account
        fields = [
            "id",
            "account_type",
            "currency",
            "status",
            "external_provider_id",
            "version",
            "balance",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "status", "version", "created_at", "updated_at"]

    def get_balance(self, obj: Account) -> dict[str, Any]:
        money = get_balance(obj)
        return {"amount": str(money.amount), "currency": money.currency}


class AccountCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = ["account_type", "currency", "external_provider_id"]

    def validate_currency(self, value: str) -> str:
        validate_currency(value)
        return value.upper()

    def to_representation(self, instance: Account) -> dict[str, Any]:
        # Return the full account representation on create (Req §8 contracts).
        return AccountSerializer(instance, context=self.context).data


class AccountUpdateSerializer(serializers.Serializer):
    """PATCH payload: optional status transition + external provider id.

    ``version`` enables optimistic-locking on status changes.
    """

    status = serializers.ChoiceField(choices=Account.Status.choices, required=False)
    external_provider_id = serializers.CharField(
        required=False, allow_null=True, allow_blank=True
    )
    version = serializers.IntegerField(required=False)
