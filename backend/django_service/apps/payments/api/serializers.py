"""Payment serializers (Req §8.9 strict validation)."""

from __future__ import annotations

from typing import Any

from rest_framework import serializers

from apps.accounts.models import Account
from apps.payments.models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            "id",
            "source_account",
            "destination_account",
            "amount",
            "currency",
            "payment_method",
            "status",
            "external_reference",
            "failure_reason",
            "scheduled_for",
            "version",
            "metadata",
            "created_at",
            "updated_at",
        ]


class PaymentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            "source_account",
            "destination_account",
            "amount",
            "currency",
            "payment_method",
            "scheduled_for",
            "metadata",
        ]

    def _owned(self, account: Account | None) -> Account | None:
        if account is None:
            return None
        user = self.context["request"].user
        if account.user_id != user.id:
            raise serializers.ValidationError("Account does not belong to you.")
        return account

    def validate_source_account(self, account: Account) -> Account:
        return self._owned(account)  # type: ignore[return-value]

    def validate_destination_account(self, account: Account | None) -> Account | None:
        return self._owned(account)

    def validate_amount(self, value: Any) -> Any:
        if value <= 0:
            raise serializers.ValidationError("Amount must be positive.")
        return value

    def to_representation(self, instance: Payment) -> dict[str, Any]:
        return PaymentSerializer(instance, context=self.context).data


class PaymentCancelSerializer(serializers.Serializer):
    version = serializers.IntegerField(required=False)
