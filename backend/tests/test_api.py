from .conftest import login, make_listing
from app.models import ListingStatus
from app.extensions import db

def test_login_normalizes_email_and_returns_role(client):
    response = login(client, "  STUDENT@UNI.EDU ")
    assert response.status_code == 200
    assert response.json["user"]["role"] == "STUDENT"
    assert "password_hash" not in response.json["user"]

def test_login_generic_failure(client):
    response = login(client, "missing@uni.edu", "wrong-password")
    assert response.status_code == 401
    assert "Invalid university email or password" in response.json["error"]["message"]

def test_unauthenticated_api_returns_401(client):
    assert client.get("/api/listings").status_code == 401

def test_student_can_create_listing_and_browse(client):
    login(client)
    response = client.post("/api/listings", json={"type":"LOST", "title":"Blue laptop bag", "description":"A blue laptop bag with a small silver tag.", "category":"Accessories", "location":"Main library", "item_date":"1400/09/01"})
    assert response.status_code == 201
    assert response.json["listing"]["status"] == "ACTIVE"
    assert response.json["listing"]["is_deleted"] is False
    assert client.get("/api/listings").json["count"] == 1

def test_invalid_listing_returns_field_errors(client):
    login(client)
    response = client.post("/api/listings", json={"type":"LOST", "title":"bad", "description":"short", "category":"wrong", "location":"x", "item_date":"2099-01-01"})
    assert response.status_code == 400
    assert set(response.json["error"]["fields"]) == {"title", "description", "category", "location", "item_date"}

def test_staff_cannot_create_listing(client):
    login(client, "staff@uni.edu", "Staff-password-1")
    response = client.post("/api/listings", json={})
    assert response.status_code == 403

def test_student_details_exposes_reporter_email_only(client, app):
    listing_id = make_listing(app)
    login(client)
    response = client.get(f"/api/listings/{listing_id}")
    assert response.status_code == 200
    assert response.json["listing"]["reporter"]["university_email"] == "student@uni.edu"
    assert "password_hash" not in str(response.json)

def test_student_cannot_view_returned_listing(client, app):
    listing_id = make_listing(app, status=ListingStatus.RETURNED)
    login(client)
    assert client.get(f"/api/listings/{listing_id}").status_code == 404

def test_student_can_return_own_listing_once(client, app):
    listing_id = make_listing(app)
    login(client)
    assert client.patch(f"/api/listings/{listing_id}/return").status_code == 200
    assert client.patch(f"/api/listings/{listing_id}/return").status_code == 409

def test_student_cannot_return_other_students_listing(client, app):
    listing_id = make_listing(app, reporter_id=3)
    login(client)
    assert client.patch(f"/api/listings/{listing_id}/return").status_code == 403

def test_staff_can_view_returned_and_soft_delete(client, app):
    active_id = make_listing(app)
    returned_id = make_listing(app, status=ListingStatus.RETURNED)
    login(client, "staff@uni.edu", "Staff-password-1")
    assert client.get("/api/staff/listings").json["count"] == 2
    assert client.patch(f"/api/staff/listings/{active_id}/return").status_code == 200
    assert client.delete(f"/api/staff/listings/{returned_id}").status_code == 200
    assert client.get("/api/staff/listings").json["count"] == 1

def test_student_cannot_access_staff_endpoints(client):
    login(client)
    assert client.get("/api/staff/listings").status_code == 403

def test_empty_search_returns_active_only(client, app):
    make_listing(app)
    make_listing(app, status=ListingStatus.RETURNED)
    login(client)
    result = client.get("/api/listings?q=%20%20").json
    assert result["count"] == 1
