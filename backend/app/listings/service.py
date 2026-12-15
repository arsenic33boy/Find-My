from datetime import datetime
from zoneinfo import ZoneInfo
from ..errors import APIError
from ..models import Listing, ListingType, ListingStatus, CATEGORIES
from .date_service import parse_item_date
from . import repository


def validate_listing_payload(data):
    if not isinstance(data, dict):
        raise APIError(400, "VALIDATION_ERROR", "Invalid listing data.")
    errors = {}
    def clean(name):
        value = data.get(name)
        return value.strip() if isinstance(value, str) else ""
    # Accept both the canonical SRS API field names and the keys used by the
    # supplied Persian form (place/date). The stored model remains canonical.
    title = clean("title")
    description = clean("description") or clean("desc")
    location = clean("location") or clean("place")
    category = clean("category")
    category = {"الکترونیکی": "Electronics", "مدارک": "Documents", "پوشاک": "Clothing",
                "لوازم جانبی": "Accessories", "سایر": "Other"}.get(category, category)
    listing_type = clean("type").upper()
    if not 5 <= len(title) <= 100: errors["title"] = "Title must contain 5 to 100 characters."
    if not 15 <= len(description) <= 500: errors["description"] = "Description must contain 15 to 500 characters."
    if category not in CATEGORIES: errors["category"] = "Choose one of the predefined categories."
    if not 2 <= len(location) <= 100: errors["location"] = "Location must contain 2 to 100 characters."
    if listing_type not in ("LOST", "FOUND"): errors["type"] = "Type must be LOST or FOUND."
    try:
        item_date = parse_item_date(data.get("item_date", data.get("date")))
        today_local = datetime.now(ZoneInfo("Asia/Tehran")).date()
        if item_date > today_local: errors["item_date"] = "Item date cannot be in the future."
    except ValueError as exc:
        errors["item_date"] = str(exc)
        item_date = None
    if errors:
        raise APIError(400, "VALIDATION_ERROR", "Please correct the listing fields.", errors)
    return {"title": title, "description": description, "category": category,
            "location": location, "type": ListingType[listing_type], "item_date": item_date}

def create_listing(data, student):
    return repository.save(Listing(**validate_listing_payload(data), reporter_id=student.id,
                                   status=ListingStatus.ACTIVE, is_deleted=False))


def student_listings(query=""):
    return repository.search(query, active_only=True)


def own_listings(user, query=""):
    return repository.search(query, active_only=False, owner=user.id)


def get_student_detail(listing_id):
    listing = repository.active(listing_id)
    if listing is None:
        raise APIError(404, "LISTING_UNAVAILABLE", "Listing not found or no longer available")
    return listing


def manageable(listing_id):
    listing = repository.get(listing_id)
    if listing is None or listing.is_deleted:
        raise APIError(404, "LISTING_NOT_FOUND", "Listing not found.")
    return listing


def mark_returned(listing_id, owner=None):
    def check():
        listing = manageable(listing_id)
        if owner is not None and listing.reporter_id != owner:
            raise APIError(403, "FORBIDDEN", "You can only update your own listings.")
        if listing.status == ListingStatus.RETURNED:
            raise APIError(409, "ALREADY_RETURNED", "This listing has already been marked as returned.")

    check()
    if not repository.transition(listing_id, owner=owner):
        check()
        raise APIError(409, "STATE_CONFLICT", "Listing state changed. Refresh and try again.")
    return repository.get(listing_id)


def mark_own_returned(listing_id, student):
    return mark_returned(listing_id, owner=student.id)
