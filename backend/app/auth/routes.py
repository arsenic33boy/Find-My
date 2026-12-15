from flask import Blueprint, jsonify
from flask_login import login_user, logout_user, current_user, login_required
from .service import authenticate
from ..errors import APIError
from ..utils import json_body

auth_bp = Blueprint("auth", __name__)

@auth_bp.post("/login")
def login():
    data = json_body()
    email, password = data.get("university_email"), data.get("password")
    if not isinstance(email, str) or not email.strip() or not isinstance(password, str) or not password.strip():
        raise APIError(400, "VALIDATION_ERROR", "University email and password are required.", {"credentials": "Enter both email and password."})
    user = authenticate(email, password)
    if user is None:
        raise APIError(401, "INVALID_CREDENTIALS", "Invalid university email or password.")
    login_user(user, remember=False, fresh=True)
    return jsonify(user=user.to_public_dict()), 200

@auth_bp.post("/logout")
@login_required
def logout():
    logout_user()
    return jsonify(message="Logged out successfully."), 200

@auth_bp.get("/me")
@login_required
def me():
    return jsonify(user=current_user.to_public_dict())
