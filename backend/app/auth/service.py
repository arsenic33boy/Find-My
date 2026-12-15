from .repository import find_user

def normalize_email(email):
    return (email or "").strip().lower()

def authenticate(email, password):
    normalized = normalize_email(email)
    if not normalized or not (password or "").strip():
        return None
    user = find_user(normalized)
    if user is None or not user.check_password(password):
        return None
    return user
