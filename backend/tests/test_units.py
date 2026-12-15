"""Unit tests with no Flask server or database."""
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.auth import service as auth
from app.errors import APIError
from app.listings import service as listings
from app.listings.date_service import parse_item_date
from app.models import ListingStatus, ListingType
from app.staff import service as staff


@pytest.fixture
def payload():
    return dict(type="FOUND", title="Laptop", description="Silver laptop case",
                category="Electronics", location="A1", item_date="1403/12/30")


@pytest.mark.parametrize("key,value", [
    ("title", " abcd "), ("title", "a"*101), ("description", "a"*14),
    ("description", "a"*501), ("location", "x"), ("location", "a"*101),
    ("type", "MISSING"), ("category", "Unknown"), ("item_date", "1402/12/30"),
    ("item_date", (date.today()+timedelta(days=1)).isoformat()), ("item_date", None)])
def test_invalid_field(payload, key, value):
    payload[key] = value
    with pytest.raises(APIError) as err:
        listings.validate_listing_payload(payload)
    assert list(err.value.fields) == [key]


def test_jalali_leap_day_and_digits():
    assert parse_item_date("۱۴۰۳/۱۲/۳۰") == date(2025, 3, 20)
    assert parse_item_date("١٤٠٤/١/١") == date(2025, 3, 21)


def test_login_normalizes_and_checks_password(monkeypatch):
    account = Mock()
    find = Mock(return_value=account)
    monkeypatch.setattr(auth, "find_user", find)
    assert auth.authenticate(" USER@UNI.EDU ", "pw") is account
    find.assert_called_once_with("user@uni.edu")
    account.check_password.assert_called_once_with("pw")


@pytest.mark.parametrize("kind", ["FOUND", "LOST"])
def test_create(payload, kind, monkeypatch):
    monkeypatch.setattr(listings.repository, "save", lambda row: row)
    row = listings.create_listing(dict(payload, type=kind), SimpleNamespace(id=9))
    assert row.reporter_id == 9 and row.type == ListingType[kind]
    assert row.status == ListingStatus.ACTIVE and not row.is_deleted


def test_browse_search_and_own_filters(monkeypatch):
    search = Mock()
    monkeypatch.setattr(listings.repository, "search", search)
    listings.student_listings("book")
    search.assert_called_with("book", active_only=True)
    listings.own_listings(SimpleNamespace(id=7))
    search.assert_called_with("", active_only=True, owner=7)
    staff.staff_listings("bag")
    search.assert_called_with("bag", active_only=False)


def test_details_only_resolve_active(monkeypatch):
    row = object()
    monkeypatch.setattr(listings.repository, "active", lambda key: row if key == 1 else None)
    assert listings.get_student_detail(1) is row
    with pytest.raises(APIError) as err:
        listings.get_student_detail(2)
    assert err.value.status == 404


@pytest.mark.parametrize("operation", ["owner", "staff", "delete"])
def test_conditional_mutations(monkeypatch, operation):
    row = SimpleNamespace(is_deleted=False, status=ListingStatus.ACTIVE, reporter_id=1)
    monkeypatch.setattr(listings.repository, "get", lambda key: row)
    write = Mock(return_value=True)
    monkeypatch.setattr(listings.repository, "transition", write)
    if operation == "delete":
        staff.staff_soft_delete(7)
        write.assert_called_once_with(7, delete=True)
    elif operation == "staff":
        staff.staff_mark_returned(7)
        write.assert_called_once_with(7, owner=None)
    else:
        listings.mark_own_returned(7, SimpleNamespace(id=1))
        write.assert_called_once_with(7, owner=1)


def test_logout_clears_session(monkeypatch):
    from app.auth import routes
    clear = Mock()
    monkeypatch.setattr(routes, "logout_user", clear)
    monkeypatch.setattr(routes, "jsonify", lambda **data: data)
    assert routes.logout.__wrapped__()[1] == 200
    clear.assert_called_once_with()


@pytest.mark.parametrize("role", ["STAFF", "STUDENT"])
def test_role_and_private_fields(role):
    from app.models import User, Role
    account = User(role=Role[role], university_email=" Demo@UNI.edu ", password_hash="hidden")
    assert account.to_public_dict() == dict(id=None, name=None, role=role, university_email="demo@uni.edu")


@pytest.mark.parametrize("deleted,owner,status,code", [
    (True, 2, ListingStatus.RETURNED, 404),
    (False, 2, ListingStatus.RETURNED, 403),
    (False, 1, ListingStatus.RETURNED, 409)])
def test_invalid_transitions_never_write(monkeypatch, deleted, owner, status, code):
    row = SimpleNamespace(is_deleted=deleted, reporter_id=owner, status=status)
    monkeypatch.setattr(listings.repository, "get", lambda key: row)
    write = Mock()
    monkeypatch.setattr(listings.repository, "transition", write)
    with pytest.raises(APIError) as error:
        listings.mark_own_returned(1, SimpleNamespace(id=1))
    assert error.value.status == code
    write.assert_not_called()
