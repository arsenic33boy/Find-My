import os
from pathlib import Path
from flask import Flask, jsonify, send_from_directory
from flask_login import LoginManager
from .config import Config
from .extensions import db, csrf
from .models import User
from .auth.routes import auth_bp
from .listings.routes import listings_bp
from .staff.routes import staff_bp
from .errors import APIError, register_error_handlers

login_manager = LoginManager()

@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None

@login_manager.unauthorized_handler
def unauthorized():
    return jsonify(error={"code": "UNAUTHORIZED", "message": "Authentication required."}), 401

def create_app(test_config=None):
    frontend_dir = Path(__file__).resolve().parents[2] / "code" / "userStoryTest" / "Submit-Ad"
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app)
    login_manager.init_app(app)
    # Resolve 401/403 before Flask-WTF checks a missing CSRF token (BR12).
    from flask import request
    from flask_login import current_user

    @app.before_request
    def authorize_api():
        if request.blueprint not in ("auth", "staff", "listings") or request.endpoint == "auth.login":
            return
        if not current_user.is_authenticated:
            return unauthorized()
        if request.blueprint in ("staff", "listings"):
            required = "STAFF" if request.blueprint == "staff" else "STUDENT"
            if current_user.role.value != required:
                raise APIError(403, "FORBIDDEN", "You do not have permission to perform this operation.")

    @app.after_request
    def private_api(response):
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    csrf.init_app(app)

    @app.get("/")
    def frontend_index():
        return send_from_directory(frontend_dir, "index.html")

    @app.get("/frontend/local-fonts.css")
    def local_fonts():
        # Optional, locally licensed webfonts. A fresh checkout uses system fonts.
        if not (frontend_dir / "local-fonts.css").is_file():
            return app.response_class("", mimetype="text/css")
        return send_from_directory(frontend_dir, "local-fonts.css")

    @app.get("/frontend/<path:filename>")
    def frontend_assets(filename):
        return send_from_directory(frontend_dir, filename)

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(listings_bp, url_prefix="/api/listings")
    app.register_blueprint(staff_bp, url_prefix="/api/staff/listings")
    register_error_handlers(app)

    @app.get("/api/health")
    def health():
        return jsonify(status="ok", service="Find My API")

    @app.get("/api/csrf-token")
    def csrf_token():
        from flask_wtf.csrf import generate_csrf
        return jsonify(csrf_token=generate_csrf())

    @app.cli.command("init-db")
    def init_db_command():
        """Create database tables."""
        with app.app_context():
            db.create_all()
        print("Find My database tables created.")

    @app.cli.command("create-user")
    def create_user_command():
        """Create a pre-registered account (registration is intentionally not public)."""
        import getpass
        from .models import Role
        from .auth.service import normalize_email
        name = input("Full name: ").strip()
        email = normalize_email(input("University email: "))
        role_text = input("Role (STUDENT/STAFF): ").strip().upper()
        password = getpass.getpass("Password (minimum 10 characters): ")
        if not name or len(name) > 100 or not email or len(email) > 255:
            raise SystemExit("Invalid name or email.")
        if role_text not in Role.__members__:
            raise SystemExit("Role must be STUDENT or STAFF.")
        if len(password) < 10:
            raise SystemExit("Password must contain at least 10 characters.")
        if User.query.filter_by(university_email=email).first():
            raise SystemExit("An account with this email already exists.")
        user = User(name=name, university_email=email, role=Role[role_text])
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        print(f"Created {role_text} account: {email}")

    @app.cli.command("seed-demo")
    def seed_demo():
        """Create local demo users without changing existing credentials."""
        import secrets
        from .models import Role
        db.create_all()
        created = []
        for name, role in [("admin", Role.STAFF), ("student", Role.STUDENT)]:
            email = name + "@demo.test"
            if User.query.filter_by(university_email=email).first():
                continue
            user = User(name=name.title(), university_email=email, role=role)
            password = secrets.token_urlsafe(12)
            user.set_password(password)
            db.session.add(user)
            created.append((email, password))
        db.session.commit()
        for email, password in created:
            print(email, password)
        if not created:
            print("Demo accounts already exist. Passwords unchanged.")

    return app
