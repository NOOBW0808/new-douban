-- P16 · PostgreSQL 14+ / UTF8 · apply once to an empty database.
BEGIN;
SET LOCAL search_path = public, pg_catalog;

-- Include Unicode spacing characters even under the C locale.
CREATE FUNCTION has_text(text) RETURNS boolean
LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE AS $$
    SELECT $1 ~ U&'[^[:space:]\0085\00A0\1680\2000-\200A\2028\2029\202F\205F\3000]'
$$;

CREATE TABLE users (
    user_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY CHECK (user_id > 0),
    username text NOT NULL CHECK (has_text(username) AND username IS NFC NORMALIZED
        AND has_text(left(username,1)) AND has_text(right(username,1))),
    password_hash text NOT NULL CHECK (has_text(password_hash)),
    nickname text NOT NULL CHECK (has_text(nickname)),
    registered_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    is_demo boolean NOT NULL DEFAULT false
);
CREATE UNIQUE INDEX users_username_ci ON users (lower(username COLLATE "und-x-icu"));
CREATE TABLE auth_sessions (
    token_hash bytea PRIMARY KEY CHECK (octet_length(token_hash) = 32),
    user_id bigint NOT NULL REFERENCES users ON DELETE CASCADE,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    expires_at timestamptz NOT NULL CHECK (expires_at > created_at)
);
CREATE INDEX sessions_user ON auth_sessions (user_id);

CREATE TABLE works (
    work_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY CHECK (work_id > 0),
    site text NOT NULL CHECK (site = 'douban_movie'),
    subject_id text NOT NULL CHECK (subject_id ~ '^[0-9]+$'),
    UNIQUE (site, subject_id)
);
CREATE TABLE source_snapshots (
    snapshot_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY CHECK (snapshot_id > 0),
    work_id bigint NOT NULL REFERENCES works ON DELETE RESTRICT,
    version_no integer NOT NULL CHECK (version_no > 0),
    url text NOT NULL CHECK (has_text(url)),
    retrieved_at timestamptz NOT NULL,
    time_source text NOT NULL CHECK (has_text(time_source)),
    method text NOT NULL CHECK (has_text(method)),
    sha256 text NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    byte_count bigint NOT NULL CHECK (byte_count > 0),
    title text NOT NULL CHECK (has_text(title)),
    year smallint NOT NULL CHECK (year BETWEEN 1 AND 9999),
    summary text NOT NULL CHECK (has_text(summary)),
    UNIQUE (work_id, sha256),
    UNIQUE (work_id, version_no)
);
CREATE INDEX snapshots_title ON source_snapshots (title, work_id);
CREATE TABLE work_releases (
    snapshot_id bigint NOT NULL REFERENCES source_snapshots ON DELETE RESTRICT,
    position integer NOT NULL CHECK (position > 0),
    release_date date NOT NULL,
    label text NOT NULL CHECK (has_text(label)),
    kind text NOT NULL CHECK (kind IN ('地区','电影节','首映','重映','特别版')),
    PRIMARY KEY (snapshot_id, position),
    UNIQUE (snapshot_id, release_date, label)
);
CREATE TABLE directors (
    director_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY CHECK (director_id > 0),
    name text NOT NULL CHECK (has_text(name))
);
CREATE TABLE work_directors (
    snapshot_id bigint NOT NULL REFERENCES source_snapshots ON DELETE RESTRICT,
    director_id bigint NOT NULL REFERENCES directors ON DELETE RESTRICT,
    position integer NOT NULL CHECK (position > 0),
    PRIMARY KEY (snapshot_id, director_id),
    UNIQUE (snapshot_id, position)
);
CREATE INDEX director_works ON work_directors (director_id, snapshot_id);
CREATE TABLE tags (
    tag_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY CHECK (tag_id > 0),
    name text NOT NULL UNIQUE CHECK (has_text(name))
);
CREATE TABLE work_tags (
    snapshot_id bigint NOT NULL REFERENCES source_snapshots ON DELETE RESTRICT,
    tag_id bigint NOT NULL REFERENCES tags ON DELETE RESTRICT,
    position integer NOT NULL CHECK (position > 0),
    PRIMARY KEY (snapshot_id, tag_id),
    UNIQUE (snapshot_id, position)
);
CREATE INDEX tag_works ON work_tags (tag_id, snapshot_id);
CREATE TABLE source_ratings (
    snapshot_id bigint PRIMARY KEY REFERENCES source_snapshots ON DELETE RESTRICT,
    value numeric NOT NULL CHECK (value BETWEEN worst AND best),
    worst numeric NOT NULL CHECK (worst = 2),
    best numeric NOT NULL CHECK (best = 10),
    locator text NOT NULL CHECK (has_text(locator))
);
CREATE TABLE source_comments (
    snapshot_id bigint NOT NULL REFERENCES source_snapshots ON DELETE RESTRICT,
    source_id text NOT NULL CHECK (source_id ~ '^[0-9]+$'),
    position integer NOT NULL CHECK (position > 0),
    body text NOT NULL CHECK (has_text(body)),
    PRIMARY KEY (snapshot_id, source_id),
    UNIQUE (snapshot_id, position)
);

CREATE TABLE work_statuses (
    user_id bigint NOT NULL REFERENCES users ON DELETE RESTRICT,
    work_id bigint NOT NULL REFERENCES works ON DELETE RESTRICT,
    status text NOT NULL CHECK (status IN ('想看','在看','看过')),
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (user_id, work_id)
);

-- The application locks the author (or follow target) first, in user_id order.
-- History is retained for audit only. Deny direct history writes/TRUNCATE/TRIGGER and sequence UPDATE.
CREATE SEQUENCE activity_seq AS bigint START WITH 1 CACHE 1 NO CYCLE;
CREATE TABLE ratings (
    user_id bigint NOT NULL REFERENCES users ON DELETE RESTRICT,
    work_id bigint NOT NULL REFERENCES works ON DELETE RESTRICT,
    stars numeric NOT NULL CHECK (stars BETWEEN 1 AND 5 AND stars = trunc(stars)),
    publication_seq bigint NOT NULL UNIQUE CHECK (publication_seq > 0),
    created_at timestamptz NOT NULL,
    version_seq bigint NOT NULL CHECK (version_seq >= publication_seq),
    updated_at timestamptz NOT NULL CHECK (updated_at >= created_at),
    PRIMARY KEY (user_id, work_id)
);
CREATE INDEX ratings_work_stars ON ratings (work_id, stars);
CREATE INDEX ratings_author_time ON ratings (user_id, created_at DESC, publication_seq DESC);
CREATE TABLE reviews (
    review_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY CHECK (review_id > 0),
    user_id bigint NOT NULL REFERENCES users ON DELETE RESTRICT,
    work_id bigint NOT NULL REFERENCES works ON DELETE RESTRICT,
    body text NOT NULL CHECK (has_text(body)),
    publication_seq bigint NOT NULL UNIQUE CHECK (publication_seq > 0),
    created_at timestamptz NOT NULL,
    version_seq bigint NOT NULL CHECK (version_seq >= publication_seq),
    updated_at timestamptz NOT NULL CHECK (updated_at >= created_at)
);
CREATE INDEX reviews_work_time ON reviews (work_id, created_at DESC, review_id);
CREATE INDEX reviews_author_time ON reviews (user_id, created_at DESC, publication_seq DESC);
CREATE TABLE rating_history (
    publication_seq bigint NOT NULL REFERENCES ratings(publication_seq) ON DELETE CASCADE,
    version_seq bigint NOT NULL CHECK (version_seq >= publication_seq),
    stars numeric NOT NULL CHECK (stars BETWEEN 1 AND 5 AND stars = trunc(stars)),
    changed_at timestamptz NOT NULL,
    PRIMARY KEY (publication_seq, version_seq)
);
CREATE TABLE review_history (
    publication_seq bigint NOT NULL REFERENCES reviews(publication_seq) ON DELETE CASCADE,
    version_seq bigint NOT NULL CHECK (version_seq >= publication_seq),
    body text NOT NULL CHECK (has_text(body)),
    changed_at timestamptz NOT NULL,
    PRIMARY KEY (publication_seq, version_seq)
);
CREATE TABLE playlists (
    playlist_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY CHECK (playlist_id > 0),
    owner_id bigint NOT NULL REFERENCES users ON DELETE RESTRICT,
    name text NOT NULL CHECK (has_text(name)),
    description text NOT NULL DEFAULT '' CHECK (description = '' OR has_text(description)),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX playlists_owner_time ON playlists (owner_id, created_at DESC, playlist_id);
CREATE FUNCTION playlist_key(text) RETURNS text
LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE SET search_path = pg_catalog AS $$
    SELECT btrim($1, U&'\0009\000A\000B\000C\000D\001C\001D\001E\001F\0020\0085\00A0\1680\2000\2001\2002\2003\2004\2005\2006\2007\2008\2009\200A\2028\2029\202F\205F\3000')
$$;
CREATE UNIQUE INDEX playlists_owner_name_key ON playlists (owner_id, playlist_key(name));
CREATE TABLE list_items (
    playlist_id bigint NOT NULL REFERENCES playlists ON DELETE CASCADE,
    work_id bigint NOT NULL REFERENCES works ON DELETE RESTRICT,
    recommendation text NOT NULL DEFAULT '' CHECK (recommendation = '' OR has_text(recommendation)),
    PRIMARY KEY (playlist_id, work_id)
);
CREATE INDEX lists_by_work ON list_items (work_id, playlist_id);
CREATE TABLE review_likes (
    user_id bigint NOT NULL REFERENCES users ON DELETE RESTRICT,
    review_id bigint NOT NULL REFERENCES reviews ON DELETE CASCADE,
    PRIMARY KEY (user_id, review_id)
);
CREATE INDEX likes_by_review ON review_likes (review_id, user_id);
CREATE TABLE follow_periods (
    start_seq bigint PRIMARY KEY CHECK (start_seq > 0),
    follower_id bigint NOT NULL REFERENCES users ON DELETE RESTRICT,
    followed_id bigint NOT NULL REFERENCES users ON DELETE RESTRICT,
    started_at timestamptz NOT NULL,
    end_seq bigint,
    ended_at timestamptz,
    CONSTRAINT no_self_follow CHECK (follower_id <> followed_id),
    CHECK ((end_seq IS NULL) = (ended_at IS NULL)),
    CHECK (end_seq > start_seq),
    CHECK (ended_at >= started_at)
);
CREATE UNIQUE INDEX one_open_follow ON follow_periods (follower_id, followed_id) WHERE end_seq IS NULL;
CREATE INDEX current_fans ON follow_periods (followed_id, follower_id) WHERE end_seq IS NULL;
CREATE INDEX periods_by_reader ON follow_periods (follower_id, followed_id, start_seq);

CREATE VIEW work_rating_stats AS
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

-- Refuse direct rewrites of row identities or source records.
CREATE FUNCTION reject_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'protected % on %', TG_OP, TG_TABLE_NAME
        USING ERRCODE = '23514', CONSTRAINT = 'protected_write';
END $$;
CREATE TRIGGER fixed_account BEFORE UPDATE OF user_id, registered_at, is_demo ON users
FOR EACH ROW EXECUTE FUNCTION reject_change();
CREATE TRIGGER fixed_session BEFORE UPDATE OF token_hash, user_id, created_at ON auth_sessions
FOR EACH ROW EXECUTE FUNCTION reject_change();
CREATE TRIGGER fixed_status BEFORE UPDATE OF user_id, work_id, updated_at ON work_statuses
FOR EACH ROW EXECUTE FUNCTION reject_change();
CREATE TRIGGER fixed_playlist BEFORE UPDATE OF playlist_id, owner_id, created_at ON playlists
FOR EACH ROW EXECUTE FUNCTION reject_change();
CREATE TRIGGER fixed_item BEFORE UPDATE OF playlist_id, work_id ON list_items
FOR EACH ROW EXECUTE FUNCTION reject_change();
CREATE TRIGGER fixed_like BEFORE UPDATE ON review_likes
FOR EACH ROW EXECUTE FUNCTION reject_change();
CREATE FUNCTION check_review_like() RETURNS trigger LANGUAGE plpgsql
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
CREATE TRIGGER fixed_rating BEFORE UPDATE OF user_id, work_id, created_at, updated_at,
    publication_seq, version_seq ON ratings FOR EACH ROW EXECUTE FUNCTION reject_change();
CREATE TRIGGER fixed_review BEFORE UPDATE OF review_id, user_id, work_id, created_at, updated_at,
    publication_seq, version_seq ON reviews FOR EACH ROW EXECUTE FUNCTION reject_change();
CREATE TRIGGER fixed_period BEFORE DELETE OR UPDATE OF start_seq, follower_id, followed_id,
    started_at, ended_at ON follow_periods FOR EACH ROW EXECUTE FUNCTION reject_change();
DO $$
DECLARE rel text;
BEGIN
    FOREACH rel IN ARRAY ARRAY['works','source_snapshots','work_releases','directors',
        'work_directors','tags','work_tags','source_ratings','source_comments'] LOOP
        EXECUTE format('CREATE TRIGGER fixed_source BEFORE UPDATE OR DELETE ON %I
                       FOR EACH ROW EXECUTE FUNCTION reject_change()', rel);
    END LOOP;
END $$;

CREATE FUNCTION refresh_status() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at := clock_timestamp();
    RETURN NEW;
END $$;
CREATE TRIGGER refresh_status BEFORE INSERT OR UPDATE OF status ON work_statuses
FOR EACH ROW EXECUTE FUNCTION refresh_status();

-- Archive only when a live value actually changes. A rejected edit rolls back
-- both this insert and the subsequent row update. Sequence gaps are harmless.
CREATE FUNCTION version_content() RETURNS trigger LANGUAGE plpgsql
SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        IF NEW.publication_seq IS NOT NULL OR NEW.version_seq IS NOT NULL OR
           NEW.created_at IS NOT NULL OR NEW.updated_at IS NOT NULL THEN
            RAISE EXCEPTION 'publication metadata generated by database'
                USING ERRCODE = '23514', CONSTRAINT = 'generated_publication';
        END IF;
        NEW.publication_seq := nextval('public.activity_seq');
        NEW.version_seq := NEW.publication_seq;
        NEW.created_at := clock_timestamp();
        NEW.updated_at := NEW.created_at;
        RETURN NEW;
    END IF;
    IF TG_TABLE_NAME = 'ratings' THEN
        IF NEW.stars IS NOT DISTINCT FROM OLD.stars THEN RETURN NEW; END IF;
        INSERT INTO public.rating_history (publication_seq, version_seq, stars, changed_at)
        VALUES (OLD.publication_seq, OLD.version_seq, OLD.stars, OLD.updated_at);
    ELSE
        IF NEW.body IS NOT DISTINCT FROM OLD.body THEN RETURN NEW; END IF;
        INSERT INTO public.review_history (publication_seq, version_seq, body, changed_at)
        VALUES (OLD.publication_seq, OLD.version_seq, OLD.body, OLD.updated_at);
    END IF;
    NEW.version_seq := nextval('public.activity_seq');
    NEW.updated_at := clock_timestamp();
    RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION version_content() FROM PUBLIC;
CREATE TRIGGER version_content BEFORE INSERT OR UPDATE ON ratings
FOR EACH ROW EXECUTE FUNCTION version_content();
CREATE TRIGGER version_content BEFORE INSERT OR UPDATE ON reviews
FOR EACH ROW EXECUTE FUNCTION version_content();

-- Nested archive inserts and FK cascades are the only writers. The runtime
-- role must also lack direct history DML, TRUNCATE and trigger privileges.
CREATE TRIGGER archive_only BEFORE INSERT OR UPDATE OR DELETE ON rating_history
FOR EACH ROW WHEN (pg_trigger_depth() = 0) EXECUTE FUNCTION reject_change();
CREATE TRIGGER archive_only BEFORE INSERT OR UPDATE OR DELETE ON review_history
FOR EACH ROW WHEN (pg_trigger_depth() = 0) EXECUTE FUNCTION reject_change();

-- To close a period explicitly SET end_seq = DEFAULT on its open row.
-- SET end_seq=NULL also closes an open row. Never include it in general updates.
CREATE FUNCTION mark_period() RETURNS trigger LANGUAGE plpgsql
SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    IF NEW.end_seq IS NOT NULL OR NEW.ended_at IS NOT NULL THEN
        RAISE EXCEPTION 'invalid or already closed follow period'
            USING ERRCODE = '23514', CONSTRAINT = 'generated_period';
    END IF;
    IF TG_OP = 'INSERT' THEN
        IF NEW.start_seq IS NOT NULL OR NEW.started_at IS NOT NULL THEN
            RAISE EXCEPTION 'start generated by database'
                USING ERRCODE = '23514', CONSTRAINT = 'generated_period';
        END IF;
        NEW.start_seq := nextval('public.activity_seq');
        NEW.started_at := clock_timestamp();
    ELSE
        NEW.end_seq := nextval('public.activity_seq');
        NEW.ended_at := clock_timestamp();
    END IF;
    RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION mark_period() FROM PUBLIC;
CREATE TRIGGER mark_period BEFORE INSERT OR UPDATE OF end_seq ON follow_periods
FOR EACH ROW EXECUTE FUNCTION mark_period();
COMMIT;
