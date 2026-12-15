from ..models import User


def find_user(email):
    return User.query.filter_by(university_email=email).first()
