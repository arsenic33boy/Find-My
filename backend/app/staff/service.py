from ..listings import repository
from ..listings.service import manageable, mark_returned
from ..errors import APIError


def staff_listings(query=""):
    return repository.search(query, active_only=False)


def staff_mark_returned(listing_id):
    return mark_returned(listing_id)


def staff_soft_delete(listing_id):
    manageable(listing_id)
    if not repository.transition(listing_id, delete=True):
        raise APIError(404, "LISTING_NOT_FOUND", "Listing not found.")
    return {"id": listing_id, "is_deleted": True}
