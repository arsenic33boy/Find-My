from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from app import create_app
from app.extensions import db
from app.listings import repository
from app.models import Role, User
from .conftest import make_listing


@pytest.mark.parametrize("role", [Role.STUDENT, Role.STAFF])
def test_simultaneous_returns_have_one_winner(tmp_path, role, monkeypatch):
    app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False,
                      "SQLALCHEMY_DATABASE_URI": "sqlite:///" + (tmp_path / "race.db").as_posix()})
    with app.app_context():
        db.create_all()
        for kind in (Role.STUDENT, Role.STAFF):
            db.session.add(User(name=kind.value, role=kind, password_hash="unused",
                                university_email=kind.value + "@demo.test"))
        db.session.commit()
        key = make_listing(app)
    barrier = Barrier(2)
    transition = repository.transition

    def simultaneous(*args, **kwargs):
        barrier.wait(timeout=5)
        return transition(*args, **kwargs)

    monkeypatch.setattr(repository, "transition", simultaneous)

    def request_return():
        client = app.test_client()
        with client.session_transaction() as session:
            session["_user_id"] = "1" if role == Role.STUDENT else "2"
        prefix = "/api" if role == Role.STUDENT else "/api/staff"
        return client.patch(f"{prefix}/listings/{key}/return").status_code

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = [pool.submit(request_return) for _ in range(2)]
            assert sorted(future.result() for future in results) == [200, 409]
    finally:
        with app.app_context():
            db.engine.dispose()
