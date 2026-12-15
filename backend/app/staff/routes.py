from flask import Blueprint, jsonify, request
from .service import staff_listings, staff_mark_returned, staff_soft_delete

staff_bp = Blueprint("staff", __name__)

@staff_bp.get("")
def browse():
    listings = staff_listings(request.args.get("q", ""))
    return jsonify(listings=[x.to_dict(include_reporter=True) for x in listings], count=len(listings))

@staff_bp.patch("/<int:listing_id>/return")
def mark_returned(listing_id):
    listing = staff_mark_returned(listing_id)
    return jsonify(message="Listing marked as returned.", listing=listing.to_dict())

@staff_bp.delete("/<int:listing_id>")
def soft_delete(listing_id):
    result = staff_soft_delete(listing_id)
    return jsonify(message="Listing soft-deleted.", listing=result)
