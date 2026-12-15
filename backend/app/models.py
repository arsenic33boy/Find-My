from datetime import datetime, timezone
from enum import Enum
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from .extensions import db

class Role(str, Enum):
    STUDENT = "STUDENT"
    STAFF = "STAFF"

class ListingType(str, Enum):
    LOST = "LOST"
    FOUND = "FOUND"

class ListingStatus(str, Enum):
    ACTIVE = "ACTIVE"
    RETURNED = "RETURNED"

CATEGORIES = ("Electronics", "Documents", "Clothing", "Accessories", "Other")

class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    university_email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum(Role, native_enum=False, values_callable=lambda e: [x.value for x in e]), nullable=False)
    listings = db.relationship("Listing", back_populates="reporter", lazy="select")

    @db.validates("university_email")
    def normalize_email(self, key, value):
        return value.strip().lower()

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_public_dict(self):
        return {"id": self.id, "name": self.name, "university_email": self.university_email, "role": self.role.value}

class Listing(db.Model):
    __tablename__ = "listings"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(500), nullable=False)
    category = db.Column(db.String(32), nullable=False)
    type = db.Column(db.Enum(ListingType, native_enum=False, values_callable=lambda e: [x.value for x in e]), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    item_date = db.Column(db.Date, nullable=False)
    reporter_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    status = db.Column(db.Enum(ListingStatus, native_enum=False, values_callable=lambda e: [x.value for x in e]), nullable=False, default=ListingStatus.ACTIVE, index=True)
    is_deleted = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    reporter = db.relationship("User", back_populates="listings")

    def to_dict(self, include_reporter=False):
        result = {
            "id": self.id, "title": self.title, "description": self.description,
            "category": self.category, "type": self.type.value, "location": self.location,
            "item_date": self.item_date.isoformat(), "reporter_id": self.reporter_id,
            "status": self.status.value, "is_deleted": self.is_deleted,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_reporter:
            result["reporter"] = {"university_email": self.reporter.university_email}
        return result
