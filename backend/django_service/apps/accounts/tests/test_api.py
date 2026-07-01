"""Account REST endpoint tests (Req §8.5, §8.7, §7.3)."""

from __future__ import annotations

import uuid

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Account
from tests.factories import AccountFactory, UserFactory

pytestmark = pytest.mark.django_db

ACCOUNTS_URL = "/api/v1/accounts/"


@pytest.fixture
def client_user():  # type: ignore[no-untyped-def]
    user = UserFactory()
    client = APIClient()
    client.force_authenticate(user=user)
    return client, user


def _key() -> str:
    return str(uuid.uuid4())


def _create_payload() -> dict:
    return {"account_type": "checking", "currency": "USD"}


def test_create_requires_idempotency_key(client_user) -> None:  # type: ignore[no-untyped-def]
    client, _ = client_user
    resp = client.post(ACCOUNTS_URL, _create_payload(), format="json")
    assert resp.status_code == 400
    assert resp["Content-Type"] == "application/problem+json"
    assert resp.json()["type"].endswith("/idempotency_key_required")


def test_create_account_returns_zero_balance(client_user) -> None:  # type: ignore[no-untyped-def]
    client, user = client_user
    resp = client.post(
        ACCOUNTS_URL,
        _create_payload(),
        format="json",
        headers={"Idempotency-Key": _key()},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "active"
    assert body["balance"] == {"amount": "0.0000", "currency": "USD"}
    assert Account.objects.filter(user=user).count() == 1


def test_idempotent_replay_returns_same_resource(client_user) -> None:  # type: ignore[no-untyped-def]
    client, user = client_user
    key = _key()
    first = client.post(
        ACCOUNTS_URL,
        _create_payload(),
        format="json",
        headers={"Idempotency-Key": key},
    )
    second = client.post(
        ACCOUNTS_URL,
        _create_payload(),
        format="json",
        headers={"Idempotency-Key": key},
    )
    assert first.status_code == 201
    assert second.status_code == 201
    assert second["Idempotency-Replayed"] == "true"
    assert first.json()["id"] == second.json()["id"]
    assert Account.objects.filter(user=user).count() == 1


def test_idempotency_conflict_on_different_payload(client_user) -> None:  # type: ignore[no-untyped-def]
    client, _ = client_user
    key = _key()
    client.post(
        ACCOUNTS_URL,
        {"account_type": "checking", "currency": "USD"},
        format="json",
        headers={"Idempotency-Key": key},
    )
    conflict = client.post(
        ACCOUNTS_URL,
        {"account_type": "savings", "currency": "EUR"},
        format="json",
        headers={"Idempotency-Key": key},
    )
    assert conflict.status_code == 409
    assert conflict.json()["type"].endswith("/idempotency_conflict")


def test_list_is_paginated_and_user_scoped(client_user) -> None:  # type: ignore[no-untyped-def]
    client, user = client_user
    AccountFactory.create_batch(3, user=user)
    AccountFactory()  # another user's account

    resp = client.get(ACCOUNTS_URL)
    assert resp.status_code == 200
    body = resp.json()
    assert set(body.keys()) == {"data", "pagination"}
    assert len(body["data"]) == 3
    assert body["pagination"]["has_next"] is False


def test_invalid_currency_rejected(client_user) -> None:  # type: ignore[no-untyped-def]
    client, _ = client_user
    resp = client.post(
        ACCOUNTS_URL,
        {"account_type": "checking", "currency": "ZZZ"},
        format="json",
        headers={"Idempotency-Key": _key()},
    )
    assert resp.status_code == 400
    assert resp.json()["type"].endswith("/validation_error")


def test_freeze_transition_and_invalid_transition(client_user) -> None:  # type: ignore[no-untyped-def]
    client, user = client_user
    account = AccountFactory(user=user, status=Account.Status.ACTIVE)
    url = f"{ACCOUNTS_URL}{account.id}/"

    frozen = client.patch(url, {"status": "frozen"}, format="json")
    assert frozen.status_code == 200
    assert frozen.json()["status"] == "frozen"
    assert frozen.json()["version"] == 1

    account.refresh_from_db()
    account.status = Account.Status.CLOSED
    account.save(update_fields=["status"])

    # closed -> frozen is illegal.
    bad = client.patch(url, {"status": "frozen"}, format="json")
    assert bad.status_code == 409
    assert bad.json()["type"].endswith("/invalid_state_transition")


def test_soft_delete_hides_account(client_user) -> None:  # type: ignore[no-untyped-def]
    client, user = client_user
    account = AccountFactory(user=user)
    url = f"{ACCOUNTS_URL}{account.id}/"

    resp = client.delete(url)
    assert resp.status_code == 204
    assert client.get(url).status_code == 404
    assert Account.all_objects.filter(pk=account.pk).exists()
