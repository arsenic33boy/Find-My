-- Select one statement in DB Browser for SQLite and run it.
-- 1. Accounts without password hashes
SELECT id, name, university_email, role
FROM users ORDER BY id;

-- 2. All reports, including hidden ones, and their reporters
SELECT l.id, l.title, l.type, l.category, l.location,
       l.item_date, l.created_at, l.status, l.is_deleted,
       u.name, u.university_email
FROM listings AS l
JOIN users AS u ON u.id = l.reporter_id
ORDER BY l.created_at DESC, l.id DESC;

-- 3. Student-visible reports
SELECT id, title, item_date
FROM listings
WHERE status = 'ACTIVE' AND is_deleted = 0
ORDER BY created_at DESC, id DESC;

-- 4. Totals by status and soft-deletion flag
SELECT status, is_deleted, COUNT(*) AS total
FROM listings
GROUP BY status, is_deleted
ORDER BY status, is_deleted;
