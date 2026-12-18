-- PostgreSQL 14+. Run as P15 schema owner with psql -X -v ON_ERROR_STOP=1.
BEGIN;
SET LOCAL search_path = public, pg_catalog, pg_temp;
SET LOCAL lock_timeout = '5s';
LOCK TABLE users, playlists, reviews, review_likes IN SHARE ROW EXCLUSIVE MODE;
CREATE OR REPLACE FUNCTION playlist_key(text) RETURNS text
LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE SET search_path = pg_catalog AS $$
    SELECT btrim($1, U&'\0009\000A\000B\000C\000D\001C\001D\001E\001F\0020\0085\00A0\1680\2000\2001\2002\2003\2004\2005\2006\2007\2008\2009\200A\2028\2029\202F\205F\3000')
$$;

DO $$
DECLARE issues jsonb;
BEGIN
    WITH conflicts AS (
        SELECT 'self_like' AS kind, jsonb_build_object('user_id',user_id,'review_id',review_id) AS records
        FROM review_likes JOIN reviews USING (review_id,user_id)
        UNION ALL
        SELECT 'username', jsonb_agg(jsonb_build_object('user_id',user_id,'username',username) ORDER BY user_id)
        FROM users GROUP BY lower(username COLLATE "und-x-icu") HAVING count(*)>1
        UNION ALL
        SELECT 'playlist', jsonb_agg(jsonb_build_object('owner_id',owner_id,'playlist_id',playlist_id,
            'name',name) ORDER BY playlist_id)
        FROM playlists GROUP BY owner_id, playlist_key(name) HAVING count(*)>1
    )
    SELECT jsonb_agg(to_jsonb(c) ORDER BY kind,records) INTO issues FROM conflicts c;
    IF issues IS NOT NULL THEN
        RAISE EXCEPTION 'Upgrade stopped: % conflict(s)', jsonb_array_length(issues)
            USING ERRCODE='23514', CONSTRAINT='p16_data_conflicts', DETAIL=issues::text,
                  HINT='Review all affected records before retrying.';
    END IF;
END $$;
ALTER TABLE users DROP CONSTRAINT IF EXISTS users_username_key;
CREATE UNIQUE INDEX IF NOT EXISTS users_username_ci ON users (lower(username COLLATE "und-x-icu"));
CREATE UNIQUE INDEX IF NOT EXISTS playlists_owner_name_key ON playlists (owner_id, playlist_key(name));

DROP TRIGGER IF EXISTS review_likes_no_self ON review_likes;
CREATE OR REPLACE FUNCTION check_review_like() RETURNS trigger LANGUAGE plpgsql
SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    IF EXISTS (SELECT FROM public.reviews
               WHERE review_id = NEW.review_id AND user_id = NEW.user_id) THEN
        RAISE EXCEPTION 'cannot like own review %', NEW.review_id
            USING ERRCODE = '23514', CONSTRAINT = 'review_likes_no_self';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER review_likes_no_self AFTER INSERT ON review_likes
FOR EACH ROW EXECUTE FUNCTION check_review_like();

ALTER TABLE users ADD COLUMN IF NOT EXISTS is_demo boolean NOT NULL DEFAULT false;
DROP TRIGGER fixed_account ON users;
CREATE TRIGGER fixed_account BEFORE UPDATE OF user_id, registered_at, is_demo ON users
FOR EACH ROW EXECUTE FUNCTION reject_change();
ALTER TABLE playlists ALTER COLUMN description SET DEFAULT '',
    DROP CONSTRAINT playlists_description_check,
    ADD CONSTRAINT playlists_description_check CHECK (description = '' OR has_text(description));
ALTER TABLE list_items ALTER COLUMN recommendation SET DEFAULT '',
    DROP CONSTRAINT list_items_recommendation_check,
    ADD CONSTRAINT list_items_recommendation_check CHECK (recommendation = '' OR has_text(recommendation));
-- Only the existing application role for this particular project DB.
DO $$
DECLARE app_role text := 'nd_' || substr(current_database(), 8) || '_app';
BEGIN
    IF left(current_database(), 7) <> 'douban_' OR
       NOT EXISTS (SELECT FROM pg_roles WHERE rolname=app_role) THEN
        RAISE EXCEPTION 'Missing project application role %', app_role;
    END IF;
    EXECUTE format('GRANT UPDATE(description) ON playlists TO %I', app_role);
    EXECUTE format('GRANT UPDATE(recommendation) ON list_items TO %I', app_role);
END $$;

-- Keep the same view OID, owner, grants, column types and downstream views.
-- Its temporary definition is invisible to other transactions.
CREATE OR REPLACE VIEW work_rating_stats AS
SELECT work_id, 0::bigint AS rating_count, 0::bigint AS star_sum,
       NULL::numeric AS avg_stars, NULL::numeric(2,1) AS display_stars,
       0::bigint AS star_1, 0::bigint AS star_2, 0::bigint AS star_3,
       0::bigint AS star_4, 0::bigint AS star_5 FROM works WHERE false;

DO $$
DECLARE t text; kind text;
BEGIN
    FOREACH t IN ARRAY ARRAY['ratings','rating_history'] LOOP
        SELECT format_type(atttypid, atttypmod) INTO STRICT kind
        FROM pg_attribute WHERE attrelid=t::regclass AND attname='stars' AND NOT attisdropped;
        IF kind = 'smallint' THEN
            EXECUTE format('ALTER TABLE %I ALTER COLUMN stars TYPE numeric USING stars::numeric', t);
        ELSIF kind <> 'numeric' THEN
            RAISE EXCEPTION 'Unexpected %.stars type %', t, kind;
        END IF;
        EXECUTE format('ALTER TABLE %I DROP CONSTRAINT %I, ADD CONSTRAINT %I
            CHECK (stars BETWEEN 1 AND 5 AND stars = trunc(stars))',
            t, t || '_stars_check', t || '_stars_check');
    END LOOP;
END $$;
CREATE OR REPLACE VIEW work_rating_stats AS
WITH votes AS (
    SELECT work_id, count(*) AS n, sum(stars::smallint) AS total,
           count(*) FILTER (WHERE stars = 1) AS n1,
           count(*) FILTER (WHERE stars = 2) AS n2,
           count(*) FILTER (WHERE stars = 3) AS n3,
           count(*) FILTER (WHERE stars = 4) AS n4,
           count(*) FILTER (WHERE stars = 5) AS n5
    FROM ratings GROUP BY work_id
)
SELECT w.work_id, coalesce(n,0) AS rating_count, coalesce(total,0) AS star_sum,
       total::numeric / n AS avg_stars,
       round(total::numeric / n, 1)::numeric(2,1) AS display_stars,
       coalesce(n1,0) AS star_1, coalesce(n2,0) AS star_2, coalesce(n3,0) AS star_3,
       coalesce(n4,0) AS star_4, coalesce(n5,0) AS star_5
FROM works w LEFT JOIN votes USING (work_id);
COMMIT;
