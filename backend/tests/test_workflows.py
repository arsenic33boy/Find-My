"""Multi-user workflows against real, disposable SQLite files with CSRF enabled."""
from datetime import date, timedelta
import sqlite3

import pytest

from app import create_app
from app.extensions import db
from app.models import Role, User

pytestmark = pytest.mark.workflow
PASSWORD = "test-session-only"
LISTINGS = "/api/listings"
STAFF = "/api/staff/listings"
REPORT = {
    "title": "کیف آبی دانشجو", "description": "یک کیف با بند سفید کنار کتابخانه",
    "location": "کتابخانه", "category": "Accessories", "type": "LOST",
    "item_date": "۱۴۰۳/۱۲/۳۰",
}


@pytest.fixture
def database(tmp_path):
    path = tmp_path / "workflow.db"
    return path


@pytest.fixture
def app_factory(database):
    apps = []

    def build():
        app = create_app({
            "TESTING": True,
            "SECRET_KEY": "workflow-test-only",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///" + database.as_posix(),
            "WTF_CSRF_ENABLED": True,
            "WTF_CSRF_CHECK_DEFAULT": True,
        })
        apps.append(app)
        return app

    yield build
    for app in apps:
        with app.app_context():
            db.session.remove()
            db.engine.dispose()


@pytest.fixture
def app(app_factory):
    app = app_factory()
    with app.app_context():
        db.create_all()
        for name, role in [("owner", Role.STUDENT), ("peer", Role.STUDENT), ("staff", Role.STAFF)]:
            user = User(name=name, role=role, university_email=f"{name}@example.test")
            user.set_password(PASSWORD)
            db.session.add(user)
        db.session.commit()
    # Each request gets its own Flask context, including concurrent logins.
    return app


def write(client, method, path, expected, data=None):
    token = client.get("/api/csrf-token").json["csrf_token"]
    result = client.open(path, method=method, json=data, headers={"X-CSRFToken": token})
    assert result.status_code == expected, result.get_data(as_text=True)
    return result.json


def sign_in(app, name):
    client = app.test_client()
    result = write(client, "POST", "/api/auth/login", 200, {
        "university_email": f"  {name.upper()}@EXAMPLE.TEST ", "password": PASSWORD,
    })
    assert result["user"]["role"] == ("STAFF" if name == "staff" else "STUDENT")
    return client


def publish(client, **changes):
    return write(client, "POST", LISTINGS, 201, {**REPORT, **changes})["listing"]


def browse(client, path=LISTINGS, q=""):
    result = client.get(path, query_string={"q": q})
    assert result.status_code == 200
    assert result.json["count"] == len(result.json["listings"])
    return result.json["listings"]


def stored(database):
    connection = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
    try:
        return connection.execute(
            "SELECT type, item_date, status, is_deleted, university_email "
            "FROM listings JOIN users ON reporter_id = users.id ORDER BY listings.id"
        ).fetchall()
    finally:
        connection.close()


def test_lost_item_from_submission_to_return(app, database):
    owner, peer, staff = [sign_in(app, name) for name in ("owner", "peer", "staff")]
    item = publish(owner)
    detail = f"{LISTINGS}/{item['id']}"
    assert browse(peer, q="  بند سفید  ") == [item]
    assert browse(peer, LISTINGS + "/mine") == []
    details = peer.get(detail).json["listing"]
    assert details["reporter"] == {"university_email": "owner@example.test"}
    assert "password_hash" not in str(details)
    write(peer, "PATCH", detail + "/return", 403)
    assert browse(owner, LISTINGS + "/mine") == [item]
    write(owner, "PATCH", detail + "/return", 200)
    write(owner, "PATCH", detail + "/return", 409)
    assert peer.get(detail).status_code == 404
    assert browse(owner, LISTINGS + "/mine") == browse(peer) == []
    assert browse(staff, STAFF)[0]["status"] == "RETURNED"
    assert stored(database) == [("LOST", "2025-03-20", "RETURNED", 0, "owner@example.test")]


def test_staff_moderation_survives_restart(app, database, app_factory):
    owner, staff = sign_in(app, "owner"), sign_in(app, "staff")
    first = publish(owner, type="FOUND")
    second = publish(owner, title="کیف سبز دانشجو")
    path = f"{STAFF}/{first['id']}"
    write(staff, "PATCH", path + "/return", 200)
    write(staff, "PATCH", path + "/return", 409)
    write(staff, "DELETE", path, 200)
    write(staff, "DELETE", path, 404)
    write(staff, "PATCH", path + "/return", 404)
    with app.app_context():
        db.engine.dispose()
    restarted = app_factory()
    assert browse(sign_in(restarted, "owner")) == [second]
    visible = browse(sign_in(restarted, "staff"), STAFF)
    assert [row["id"] for row in visible] == [second["id"]]
    assert stored(database) == [
        ("FOUND", "2025-03-20", "RETURNED", 1, "owner@example.test"),
        ("LOST", "2025-03-20", "ACTIVE", 0, "owner@example.test"),
    ]


def test_sessions_and_role_permissions_are_independent(app, database):
    student, staff = sign_in(app, "owner"), sign_in(app, "staff")
    item = publish(student)
    path = f"{STAFF}/{item['id']}"
    write(student, "DELETE", path, 403)
    write(staff, "POST", LISTINGS, 403, REPORT)
    assert staff.delete(path).status_code == 400  # Missing CSRF token
    write(student, "POST", "/api/auth/logout", 200)
    assert student.get("/api/auth/me").status_code == 401
    assert student.get(LISTINGS).status_code == 401
    assert student.delete(path).status_code == 401
    assert len(browse(staff, STAFF)) == 1
    write(staff, "DELETE", path, 200)
    assert browse(sign_in(app, "peer")) == []
    assert stored(database)[0][2:4] == ("ACTIVE", 1)


def test_invalid_submissions_leave_no_rows_then_valid_jalali_date_saves(app, database):
    student = sign_in(app, "owner")
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    for field, value in [("item_date", "۱۴۰۲/۱۲/۳۰"), ("item_date", tomorrow),
                         ("title", "  "), ("category", "invalid"), ("location", "x")]:
        error = write(student, "POST", LISTINGS, 400, {**REPORT, field: value})
        assert field in error["error"]["fields"]
        assert stored(database) == []
    item = publish(student, type="FOUND", reporter_id=999, status="RETURNED", is_deleted=True)
    assert item["item_date"] == "2025-03-20"
    assert stored(database) == [("FOUND", "2025-03-20", "ACTIVE", 0, "owner@example.test")]


def test_search_respects_visibility_and_literal_wildcards(app):
    owner, peer, staff = [sign_in(app, name) for name in ("owner", "peer", "staff")]
    public = publish(owner, title="Notebook 50%_Blue")
    returned = publish(peer, title="Notebook Red")
    deleted = publish(peer, title="Notebook Green")
    write(peer, "PATCH", f"{LISTINGS}/{returned['id']}/return", 200)
    write(staff, "DELETE", f"{STAFF}/{deleted['id']}", 200)
    for query in ("  NOTEbook  ", "   ", "%_", "بند سفید"):
        assert browse(peer, q=query) == [public]
    assert browse(owner, q="red") == []
    assert browse(staff, STAFF, "green") == []
    assert {row["id"] for row in browse(staff, STAFF, "notebook")} == {public["id"], returned["id"]}
