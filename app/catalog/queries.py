"""Read-only catalog queries. All statements for a detail use one database snapshot."""

# Positions are unique positive integers per snapshot. Equality with the maximum
# requires at least one row and no gaps. Never filter by search terms before latest.
COMPLETE = """
WITH complete AS (
    SELECT s.*, sr.value, sr.worst, sr.best
    FROM source_snapshots s JOIN source_ratings sr USING (snapshot_id)
    WHERE (SELECT count(*) = max(position) FROM work_releases WHERE snapshot_id = s.snapshot_id)
      AND (SELECT count(*) = max(position) FROM work_directors WHERE snapshot_id = s.snapshot_id)
      AND (SELECT count(*) = max(position) FROM work_tags WHERE snapshot_id = s.snapshot_id)
      AND (SELECT count(*) = max(position) FROM source_comments WHERE snapshot_id = s.snapshot_id)
)
"""

LATEST = COMPLETE + """
, latest AS (
    SELECT DISTINCT ON (work_id) work_id, snapshot_id, version_no, title, year, summary
    FROM complete ORDER BY work_id, version_no DESC
)
"""

PAGE = LATEST + """
, params AS (
    SELECT lower(%(q)s::text) AS q, %(tags)s::bigint[] AS ids
), matches AS (
    SELECT work_id, title, year,
           CASE WHEN q = '' OR lower(normalize(title, NFC)) = q THEN 0
                WHEN strpos(lower(normalize(title, NFC)), q) = 1 THEN 1
                ELSE 2 END AS priority
    FROM latest s CROSS JOIN params
    WHERE (q = '' OR strpos(lower(normalize(title, NFC)), q) > 0)
      AND NOT EXISTS (
          SELECT FROM unnest(ids) AS wanted(tag_id)
          WHERE NOT EXISTS (
              SELECT FROM work_tags wt
              WHERE wt.snapshot_id = s.snapshot_id AND wt.tag_id = wanted.tag_id
          )
      )
)
SELECT count(*) AS total,
       ARRAY(SELECT jsonb_build_object('work_id', work_id, 'title', title, 'year', year)
             FROM matches ORDER BY priority, title, work_id
             LIMIT %(limit)s OFFSET %(offset)s) AS items
FROM matches
"""

TAGS = LATEST + """
SELECT DISTINCT t.tag_id, t.name
FROM latest JOIN work_tags USING (snapshot_id) JOIN tags t USING (tag_id)
ORDER BY t.name, t.tag_id
"""

DETAIL = LATEST + """
SELECT w.work_id, w.site, w.subject_id, s.version_no, s.title, s.year, s.summary,
       ARRAY(SELECT jsonb_build_object('release_date', release_date, 'label', label, 'kind', kind)
             FROM work_releases WHERE snapshot_id = s.snapshot_id ORDER BY position) AS releases,
       ARRAY(SELECT jsonb_build_object('director_id', director_id, 'name', name)
             FROM work_directors JOIN directors USING (director_id)
             WHERE snapshot_id = s.snapshot_id ORDER BY position) AS directors,
       ARRAY(SELECT jsonb_build_object('tag_id', tag_id, 'name', name)
             FROM work_tags JOIN tags USING (tag_id)
             WHERE snapshot_id = s.snapshot_id ORDER BY position) AS tags
FROM works w LEFT JOIN latest s USING (work_id)
WHERE w.work_id = %s
"""

SOURCES = COMPLETE + """
SELECT snapshot_id, version_no, url, retrieved_at, time_source, method,
       jsonb_build_object('value', value, 'worst', worst, 'best', best) AS reference_rating,
       ARRAY(SELECT jsonb_build_object('source_id', source_id, 'body', body)
             FROM source_comments WHERE snapshot_id = s.snapshot_id ORDER BY position) AS comments
FROM complete s WHERE work_id = %s ORDER BY version_no
"""

STATS = """
SELECT work_id, rating_count, star_sum, avg_stars::text, display_stars::text,
       star_1, star_2, star_3, star_4, star_5
FROM work_rating_stats WHERE work_id = %s
"""

REVIEWS = """
SELECT r.review_id, r.user_id, r.work_id, r.body, r.publication_seq, r.created_at,
       r.version_seq, r.updated_at, u.nickname, u.is_demo,
       (SELECT count(*) FROM review_likes l WHERE l.review_id = r.review_id) AS like_count
FROM reviews r JOIN users u USING (user_id)
WHERE r.work_id = %s ORDER BY r.created_at DESC, r.review_id
"""
