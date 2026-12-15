from sqlalchemy import or_, update
from ..extensions import db
from ..models import Listing, ListingStatus


def save(listing):
    db.session.add(listing)
    db.session.commit()
    return listing


def get(listing_id):
    return db.session.get(Listing, listing_id)


def active(listing_id):
    return Listing.query.filter_by(id=listing_id, status=ListingStatus.ACTIVE, is_deleted=False).first()


def search(query, *, active_only, owner=None):
    rows = Listing.query.filter_by(is_deleted=False)
    if active_only:
        rows = rows.filter_by(status=ListingStatus.ACTIVE)
    if owner is not None:
        rows = rows.filter_by(reporter_id=owner)
    term = query.strip()
    if term:
        rows = rows.filter(or_(Listing.title.icontains(term, autoescape=True),
                               Listing.description.icontains(term, autoescape=True),
                               Listing.location.icontains(term, autoescape=True)))
    return rows.order_by(Listing.created_at.desc(), Listing.id.desc()).all()


def transition(listing_id, *, delete=False, owner=None):
    # Repeat preconditions in the write so concurrent requests cannot both win.
    stmt = update(Listing).where(Listing.id == listing_id, Listing.is_deleted.is_(False))
    if delete:
        stmt = stmt.values(is_deleted=True)
    else:
        if owner is not None:
            stmt = stmt.where(Listing.reporter_id == owner)
        stmt = stmt.where(Listing.status == ListingStatus.ACTIVE).values(status=ListingStatus.RETURNED)
    result = db.session.execute(stmt)
    db.session.commit()
    return result.rowcount == 1
