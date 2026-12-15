"""SRS regression tests. Every test uses an isolated in-memory SQLite database."""
from datetime import date, timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Listing, ListingStatus, Role, User
from .conftest import login, make_listing


def staff(client):
    response = login(client, "staff@uni.edu", "Staff-password-1")
    assert response.json["user"]["role"] == "STAFF"


@pytest.mark.parametrize("email,password", [("  ", "pw"), ("a@b.test", "  "), (None, "p"), ("x", None)])
def test_blank_credentials(client, email, password):
    assert login(client, email, password).status_code == 400


def test_invalid_credentials_are_indistinguishable(client):
    assert login(client, "missing@uni.edu", "bad").json == login(client, password="bad").json


def test_normalized_email_unique(app):
    user = User(name="Duplicate", role=Role.STUDENT, university_email=" STUDENT@UNI.EDU ", password_hash="unused")
    db.session.add(user)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_csrf_session_login_and_logout(app, client):
    app.config.update(WTF_CSRF_ENABLED=True, WTF_CSRF_CHECK_DEFAULT=True)
    assert login(client).json["error"]["code"] == "CSRF_FAILED"
    headers = {"X-CSRFToken": client.get("/api/csrf-token").json["csrf_token"]}
    response = client.post("/api/auth/login", headers=headers, json={
        "university_email": "student@uni.edu", "password": "Student-password-1", "role": "STAFF"})
    assert response.status_code == 200
    assert client.get("/api/auth/me").json["user"]["role"] == "STUDENT"
    assert client.post("/api/auth/logout").status_code == 400
    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/me").status_code == 401


@pytest.mark.parametrize("method,path", [
    ("post", "/listings"), ("get", "/listings/mine"), ("get", "/listings/1"),
    ("patch", "/listings/1/return"), ("get", "/staff/listings"),
    ("patch", "/staff/listings/1/return"), ("delete", "/staff/listings/1")])
def test_authentication_before_csrf(app, client, method, path):
    app.config.update(WTF_CSRF_ENABLED=True, WTF_CSRF_CHECK_DEFAULT=True)
    assert client.open("/api" + path, method=method.upper()).status_code == 401


@pytest.mark.parametrize("kind", ["LOST", "FOUND"])
def test_create_ignores_forged_fields_and_appears_immediately(client, kind):
    login(client)
    data = dict(type=kind, description="  Detailed description  ", title="  Laptop  ",
                location=" A1 ", category="Other", item_date=date.today().isoformat(),
                reporter_id=3, is_deleted=True, status="RETURNED")
    response = client.post("/api/listings", json=data)
    assert response.status_code == 201
    row = response.json["listing"]
    assert row["type"] == kind and row["title"] == "Laptop" and row["location"] == "A1"
    assert row["reporter_id"] == 1 and row["created_at"]
    assert row["status"] == "ACTIVE" and not row["is_deleted"]
    assert client.get("/api/listings/mine").json["listings"] == [row]


def test_invalid_data_is_not_saved(client):
    login(client)
    assert client.post("/api/listings", json={}).status_code == 400
    assert Listing.query.count() == 0


def test_search_and_visibility(app, client):
    own = make_listing(app)
    make_listing(app, reporter_id=3)
    make_listing(app, deleted=True)
    make_listing(app, status=ListingStatus.RETURNED)
    login(client)
    for term in ["  LAPTOP ", " SiLvEr ", "   "]:
        assert client.get("/api/listings", query_string={"q": term}).json["count"] == 2
    for term in ["missing", "%", "_"]:
        result = client.get("/api/listings", query_string={"q": term}).json
        assert result["count"] == 0 and result["message"] == "No matching items found."
    assert [r["id"] for r in client.get("/api/listings/mine?q=blue").json["listings"]] == [own]
    assert client.get("/api/listings/mine?q=absent").json["count"] == 0


@pytest.mark.parametrize("state", ["deleted", "missing", "returned"])
def test_unavailable_details(app, client, state):
    key = 999 if state == "missing" else make_listing(app, deleted=state == "deleted",
            status=ListingStatus.RETURNED if state == "returned" else ListingStatus.ACTIVE)
    login(client)
    r = client.get(f"/api/listings/{key}")
    assert r.status_code == 404
    assert r.json["error"]["message"] == "Listing not found or no longer available"


def test_student_return_hidden_everywhere(app, client):
    key = make_listing(app)
    login(client)
    assert client.patch(f"/api/listings/{key}/return").status_code == 200
    for path in ["", "?q=blue", "/mine"]:
        assert client.get("/api/listings" + path).json["count"] == 0
    assert client.get(f"/api/listings/{key}").status_code == 404


def test_student_error_precedence(app, client):
    returned = make_listing(app, reporter_id=3, status=ListingStatus.RETURNED)
    deleted = make_listing(app, reporter_id=3, deleted=True)
    login(client)
    for key, code in [(returned, 403), (deleted, 404), (999, 404)]:
        assert client.patch(f"/api/listings/{key}/return").status_code == code
    assert client.delete("/api/staff/listings/999").status_code == 403
    assert client.patch("/api/staff/listings/999/return").status_code == 403


@pytest.mark.parametrize("returned", [False, True])
def test_staff_search_return_delete_and_retention(app, client, returned):
    key = make_listing(app)
    staff(client)
    path = f"/api/staff/listings/{key}"
    if returned:
        assert client.patch(path + "/return").status_code == 200
        assert client.patch(path + "/return").status_code == 409
    assert client.get("/api/staff/listings?q=%20SILVER").json["count"] == 1
    assert client.get("/api/staff/listings?q=missing").json["count"] == 0
    assert client.delete(path).status_code == 200
    assert db.session.get(Listing, key).is_deleted
    assert client.get("/api/staff/listings").json["count"] == 0
    for target in [path, "/api/staff/listings/999"]:
        assert client.delete(target).status_code == 404
        assert client.patch(target + "/return").status_code == 404


def test_demo_seed_never_overwrites(app):
    runner = app.test_cli_runner()
    assert runner.invoke(args=["seed-demo"]).exit_code == 0
    admin = User.query.filter_by(university_email="admin@demo.test").one()
    before = admin.password_hash
    assert admin.role == Role.STAFF
    assert runner.invoke(args=["seed-demo"]).exit_code == 0
    assert admin.password_hash == before and User.query.count() == 5
