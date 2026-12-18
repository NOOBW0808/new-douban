"""Read-only catalog queries. All statements for a detail use one database snapshot."""

# A positive unique position per snapshot makes count = max equivalent to 1..n.
def _complete(alias):
    assert alias in ("s", "newer")
    return " AND ".join(
        f"(SELECT count(*) = max(position) FROM {table} WHERE snapshot_id = {alias}.snapshot_id)"
        for table in ("work_releases", "work_directors", "work_tags", "source_comments")
    )


COMPLETE = f"""
WITH complete AS (
    SELECT s.* FROM source_snapshots s WHERE {_complete("s")}
)
"""

# Use the (work_id, version_no) index for a single card, e.g. after ranking.
LATEST_CARD = f"""
    SELECT s.title, s.year FROM source_snapshots s
    WHERE s.work_id = page.work_id AND {_complete("s")}
    ORDER BY s.version_no DESC LIMIT 1
"""

LATEST = COMPLETE + """
, latest AS (
    SELECT DISTINCT ON (work_id) work_id, snapshot_id, version_no, title, year, summary
    FROM complete ORDER BY work_id, version_no DESC
)
"""

_PAGE_RESULTS = """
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

PAGE = LATEST + _PAGE_RESULTS

# The GIN filter ignores character order and multiplicity. _PAGE_RESULTS checks
# literal substrings and tags. Any newer complete version vetoes an old hit,
# even when the newer title or tags do not match.
SEARCH = f"""
WITH latest AS (
    SELECT s.work_id, s.snapshot_id, s.title, s.year
    FROM source_snapshots s
    WHERE string_to_array(lower(normalize(s.title, NFC)), NULL)
          @> string_to_array(lower(%(q)s::text), NULL)
      AND {_complete("s")}
      AND NOT EXISTS (
          SELECT FROM source_snapshots newer
          WHERE newer.work_id = s.work_id AND newer.version_no > s.version_no
            AND {_complete("newer")}
      )
)
""" + _PAGE_RESULTS

TAGS = LATEST + """
SELECT DISTINCT t.tag_id, t.name
FROM latest JOIN work_tags USING (snapshot_id) JOIN tags t USING (tag_id)
ORDER BY t.name, t.tag_id
"""

DETAIL = LATEST + """
SELECT w.work_id, w.site, w.subject_id, s.version_no, s.title, s.year, s.summary,
       ARRAY(SELECT jsonb_build_object('release_date', release_date, 'label', label, 'kind', kind)
             FROM work_releases WHERE snapshot_id = s.snapshot_id ORDER BY position) AS releases,
       ARRAY(SELECT jsonb_build_object('name', name)
             FROM work_directors
             WHERE snapshot_id = s.snapshot_id ORDER BY position) AS directors,
       ARRAY(SELECT jsonb_build_object('tag_id', tag_id, 'name', name)
             FROM work_tags JOIN tags USING (tag_id)
             WHERE snapshot_id = s.snapshot_id ORDER BY position) AS tags
FROM works w LEFT JOIN latest s USING (work_id)
WHERE w.work_id = %s
"""

SOURCES = COMPLETE + """
SELECT snapshot_id, version_no, url, retrieved_at, time_source, method,
       jsonb_build_object('value', source_rating, 'worst', 2, 'best', 10) AS reference_rating,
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
       r.updated_at, u.nickname, u.is_demo,
       (SELECT count(*) FROM review_likes l WHERE l.review_id = r.review_id) AS like_count
FROM reviews r JOIN users u USING (user_id)
WHERE r.work_id = %s ORDER BY r.created_at DESC, r.review_id
"""
