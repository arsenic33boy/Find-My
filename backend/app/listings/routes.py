from flask import Blueprint, jsonify, request
from flask_login import current_user
from .service import create_listing, student_listings, get_student_detail, own_listings, mark_own_returned
from ..utils import json_body

listings_bp = Blueprint("listings", __name__)

@listings_bp.post("")
def create():
    listing = create_listing(json_body(), current_user)
    return jsonify(listing=listing.to_dict()), 201

@listings_bp.get("")
def browse():
    listings = student_listings(request.args.get("q", ""))
    return jsonify(listings=[x.to_dict() for x in listings], count=len(listings),
                   message=None if listings else "No matching items found.")

@listings_bp.get("/mine")
def mine():
    listings = own_listings(current_user, request.args.get("q", ""))
    return jsonify(listings=[x.to_dict() for x in listings], count=len(listings))

@listings_bp.get("/<int:listing_id>")
def details(listing_id):
    listing = get_student_detail(listing_id)
    return jsonify(listing=listing.to_dict(include_reporter=True))

@listings_bp.patch("/<int:listing_id>/return")
def return_listing(listing_id):
    listing = mark_own_returned(listing_id, current_user)
    return jsonify(message="Listing marked as returned.", listing=listing.to_dict())
