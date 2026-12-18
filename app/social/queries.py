"""Q3 and Q5 from docs/database.md. The reader always comes from the session."""

FOLLOWING = """
SELECT u.user_id, u.nickname FROM follow_periods f
JOIN users u ON u.user_id = f.followed_id
WHERE f.follower_id = %s AND f.end_seq IS NULL ORDER BY u.user_id
"""

FOLLOWERS = """
SELECT u.user_id, u.nickname FROM follow_periods f
JOIN users u ON u.user_id = f.follower_id
WHERE f.followed_id = %s AND f.end_seq IS NULL ORDER BY u.user_id
"""

RECORDS = {
    "statuses": """
        SELECT user_id, work_id, status, updated_at FROM work_statuses
        WHERE user_id = %s ORDER BY updated_at DESC, work_id
    """,
    "ratings": """
        SELECT user_id, work_id, stars::smallint AS stars, publication_seq, created_at, version_seq, updated_at
        FROM ratings WHERE user_id = %s ORDER BY created_at DESC, publication_seq DESC
    """,
    "reviews": """
        SELECT r.review_id, r.user_id, r.work_id, r.body, r.publication_seq,
               r.created_at, r.version_seq, r.updated_at, u.nickname, u.is_demo,
               (SELECT count(*) FROM review_likes l WHERE l.review_id = r.review_id) AS like_count
        FROM reviews r JOIN users u USING (user_id)
        WHERE r.user_id = %s ORDER BY r.created_at DESC, r.publication_seq DESC
    """,
    "playlists": """
        SELECT playlist_id, owner_id, name, description, created_at FROM playlists
        WHERE owner_id = %s ORDER BY created_at DESC, playlist_id
    """,
}

# One open follow per pair, independent of publication time. Page both kinds together.
FEED = """
WITH live AS (
    SELECT 'rating' AS kind, publication_seq, user_id, work_id, created_at,
           version_seq, updated_at, stars::smallint AS stars, NULL::bigint AS review_id, NULL::text AS body
    FROM ratings
    UNION ALL
    SELECT 'review', publication_seq, user_id, work_id, created_at,
           version_seq, updated_at, NULL::smallint, review_id, body
    FROM reviews
), recent AS (
    SELECT l.*
    FROM follow_periods f JOIN live l ON l.user_id = f.followed_id
    WHERE f.follower_id = %(reader)s AND f.end_seq IS NULL
      AND (%(at)s::timestamptz IS NULL OR
           (l.created_at, l.publication_seq) < (%(at)s::timestamptz, %(seq)s::bigint))
    ORDER BY l.created_at DESC, l.publication_seq DESC LIMIT %(size)s
)
SELECT * FROM recent ORDER BY created_at, publication_seq
"""
