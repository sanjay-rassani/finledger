"""Shared factory_boy factories (Req §12)."""

from __future__ import annotations

from typing import Any

import factory
from django.contrib.auth import get_user_model

from apps.accounts.models import Account

User = get_user_model()


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User
        skip_postgeneration_save = True

    email = factory.Sequence(lambda n: f"user{n}@finledger.local")
    full_name = "Test User"
    status = "active"

    @classmethod
    def _create(cls, model_class: type, *args: Any, **kwargs: Any) -> Any:
        password = kwargs.pop("password", "Testpass!12345")
        manager = cls._get_manager(model_class)
        return manager.create_user(*args, password=password, **kwargs)


class AccountFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Account

    user = factory.SubFactory(UserFactory)
    account_type = Account.AccountType.CHECKING
    currency = "USD"
    status = Account.Status.ACTIVE
