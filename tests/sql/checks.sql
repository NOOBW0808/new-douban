-- All fixtures are synthetic. Each top-level statement commits separately.
CREATE FUNCTION pg_temp.verify(label text, ok boolean) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    IF ok IS DISTINCT FROM true THEN RAISE EXCEPTION 'FAILED %', label; END IF;
    RAISE NOTICE 'PASS %', label;
END $$;
SELECT pg_temp.verify('P16 20 tables 92 columns 24 FKs 1 view',
    (SELECT count(*) = 20 FROM pg_tables WHERE schemaname='public') AND
    (SELECT count(*) = 92 FROM information_schema.columns WHERE table_schema='public'
        AND table_name <> 'work_rating_stats') AND
    (SELECT count(*) = 24 FROM pg_constraint WHERE connamespace='public'::regnamespace AND contype='f') AND
    (SELECT count(*) = 1 FROM pg_views WHERE schemaname='public'));

-- Reusable failure check. A nested block rolls back its failed statement.
-- Compare the entire target table before/after, including original timestamps.
CREATE FUNCTION pg_temp.reject(label text, target regclass, stmt text,
                               expected_code text, expected_object text)
RETURNS void LANGUAGE plpgsql AS $$
DECLARE
    inspect text := format('SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)), ''[]'') FROM %s t', target);
    before_rows jsonb;
    after_rows jsonb;
    code text;
    obj text;
    col text;
    msg text;
BEGIN
    EXECUTE inspect INTO before_rows;
    BEGIN
        EXECUTE stmt;
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS code = RETURNED_SQLSTATE, obj = CONSTRAINT_NAME,
                                col = COLUMN_NAME, msg = MESSAGE_TEXT;
    END;
    EXECUTE inspect INTO after_rows;
    obj := coalesce(nullif(obj,''), col);
    RAISE NOTICE '% expected=%/% actual=%/% error=% rows=%->% old=% unchanged=%',
        label, expected_code, expected_object, code, obj, msg,
        jsonb_array_length(before_rows), jsonb_array_length(after_rows),
        before_rows, before_rows = after_rows;
    IF code IS DISTINCT FROM expected_code OR obj IS DISTINCT FROM expected_object
       OR before_rows IS DISTINCT FROM after_rows THEN
        RAISE EXCEPTION 'FAILED % statement %',label,stmt;
    END IF;
END $$;

-- A=1, B=2, C=3. A and B share a nickname. X=1, Y=2.
INSERT INTO users(username,password_hash,nickname)
VALUES ('A','synthetic','甲'), ('B','synthetic','甲'), ('C','synthetic','丙');
INSERT INTO works(site,subject_id) VALUES ('douban_movie','100'), ('douban_movie','101');
INSERT INTO source_snapshots(work_id,version_no,url,retrieved_at,time_source,method,
                             sha256,byte_count,title,year,summary)
SELECT work_id,1,'https://example.invalid/'||subject_id,now(),'file_mtime_utc','offline',
       repeat(work_id::text,64),1,'synthetic',2000+work_id,'sample' FROM works ORDER BY work_id;
INSERT INTO work_releases VALUES (1,1,'2001-01-01','test','首映');
INSERT INTO directors(name) VALUES ('test'),('test');
INSERT INTO work_directors VALUES (1,1,1),(1,2,2);
INSERT INTO tags(name) VALUES ('a'),('b');
INSERT INTO work_tags VALUES (1,1,1),(1,2,2);
INSERT INTO source_ratings VALUES (1,7.5,2,10,'synthetic');
INSERT INTO source_comments VALUES (1,'101',1,'source');
INSERT INTO reviews(user_id,work_id,body) VALUES (1,1,'C1'),(1,1,'C2'),(2,1,'C3');
INSERT INTO ratings(user_id,work_id,stars) VALUES (1,2,4);
SELECT pg_temp.verify('controls: 2 tags 3 site reviews 1 source review 7.5 source Y=4',
    (SELECT count(*)=2 FROM work_tags WHERE snapshot_id=1) AND
    (SELECT count(*)=3 FROM reviews WHERE work_id=1) AND
    (SELECT count(*)=2 FROM reviews WHERE work_id=1 AND user_id=1) AND
    (SELECT count(*)=1 FROM source_comments WHERE snapshot_id=1) AND
    (SELECT value=7.5 FROM source_ratings WHERE snapshot_id=1) AND
    (SELECT stars=4 FROM ratings WHERE user_id=1 AND work_id=2));
SELECT pg_temp.reject('T5 username','users',
    $$INSERT INTO users(username,password_hash,nickname) VALUES ('A','other','x')$$,
    '23505','users_username_ci');
SELECT pg_temp.reject('T5 required','users',
    $$INSERT INTO users(username,password_hash,nickname) VALUES ('D','synthetic',NULL)$$,
    '23502','nickname');
SELECT pg_temp.reject('T5 blank','users',
    $$INSERT INTO users(username,password_hash,nickname) VALUES ('D','synthetic',E'\t　')$$,
    '23514','users_nickname_check');
INSERT INTO auth_sessions(token_hash,user_id,expires_at)
VALUES (decode(repeat('a0',32),'hex'),1,now()+interval '1 hour');
SELECT pg_temp.reject('session digest','auth_sessions',
    $$INSERT INTO auth_sessions(token_hash,user_id,expires_at) VALUES ('x',1,now()+interval '1 hour')$$,
    '23514','auth_sessions_token_hash_check');
SELECT pg_temp.reject('T5 FK','ratings',
    'INSERT INTO ratings(user_id,work_id,stars) VALUES (1,999,4)',
    '23503','ratings_work_id_fkey');
SELECT pg_temp.reject('T5 low','ratings',
    'INSERT INTO ratings(user_id,work_id,stars) VALUES (1,1,0)',
    '23514','ratings_stars_check');
SELECT pg_temp.reject('T5 high','ratings',
    'INSERT INTO ratings(user_id,work_id,stars) VALUES (1,1,6)',
    '23514','ratings_stars_check');
SELECT pg_temp.reject('T5 null stars','ratings',
    'INSERT INTO ratings(user_id,work_id,stars) VALUES (1,1,NULL)',
    '23502','stars');
SELECT pg_temp.reject('D07 forged publication','ratings',
    'INSERT INTO ratings(user_id,work_id,stars,publication_seq) VALUES (1,1,5,9999)',
    '23514','generated_publication');

-- Rank the true rational mean. The work ID affects display order only.
CREATE TEMP VIEW board AS
SELECT a.*, 1 + (SELECT count(*) FROM work_rating_stats b
    WHERE (b.star_sum::numeric * a.rating_count, b.rating_count) >
          (a.star_sum::numeric * b.rating_count, a.rating_count)) AS rank_no
FROM work_rating_stats a WHERE a.rating_count > 0;
CREATE FUNCTION pg_temp.t6(step text, expected smallint[], expected_order bigint[])
RETURNS void LANGUAGE plpgsql AS $$
DECLARE
    x work_rating_stats%ROWTYPE;
    details text;
    raw smallint[];
    bins bigint[];
    total bigint;
    n bigint;
    mean numeric;
    ids bigint[];
    ranks bigint[];
BEGIN
    SELECT string_agg(user_id||'='||stars,',' ORDER BY user_id),
           coalesce(array_agg(stars ORDER BY user_id),'{}')
    INTO details,raw FROM ratings WHERE work_id=1;
    SELECT array_agg(cardinality(array_positions(raw,s::smallint)) ORDER BY s),
           sum(s*cardinality(array_positions(raw,s::smallint)))
    INTO bins,total FROM generate_series(1,5) s;
    n := cardinality(raw);
    mean := total::numeric/nullif(n,0);
    SELECT * INTO STRICT x FROM work_rating_stats WHERE work_id=1;
    SELECT array_agg(work_id ORDER BY rank_no,work_id), array_agg(rank_no ORDER BY rank_no,work_id)
      INTO ids,ranks FROM board;
    RAISE NOTICE 'T6 % expected=% raw=% n=% sum=% mean=% bins=% view=% X/Y order=% ranks=%',
        step,expected,details,n,total,mean,bins,x,ids,ranks;
    PERFORM pg_temp.verify(step, raw=expected AND x.rating_count=n AND x.star_sum=total
        AND x.avg_stars IS NOT DISTINCT FROM mean
        AND x.display_stars IS NOT DISTINCT FROM round(mean,1)
        AND bins=ARRAY[x.star_1,x.star_2,x.star_3,x.star_4,x.star_5]
        AND n=x.star_1+x.star_2+x.star_3+x.star_4+x.star_5
        AND total=x.star_1+2*x.star_2+3*x.star_3+4*x.star_4+5*x.star_5
        AND (SELECT count(*)=1 AND min(stars)=4 FROM ratings WHERE work_id=2)
        AND (SELECT avg_stars=4 AND rating_count=1 AND star_4=1 FROM board WHERE work_id=2)
        AND ids=expected_order
        AND ranks=CASE WHEN n=0 THEN ARRAY[1]::bigint[] WHEN mean=4 AND n=1 THEN ARRAY[1,1]::bigint[]
                       ELSE ARRAY[1,2]::bigint[] END);
END $$;
SELECT pg_temp.t6('0','{}','{2}');
INSERT INTO ratings(user_id,work_id,stars) VALUES (1,1,5);
SELECT pg_temp.t6('1','{5}','{1,2}');
SELECT pg_temp.reject('T5 duplicate rating','ratings',
    'INSERT INTO ratings(user_id,work_id,stars) VALUES (1,1,1)','23505','ratings_pkey');
-- Simulate an actor-qualified update by B targeting A. HTTP permission checks are separate.
WITH changed AS (UPDATE ratings SET stars=1 WHERE user_id=2 AND work_id=1 AND
    publication_seq=(SELECT publication_seq FROM ratings WHERE user_id=1 AND work_id=1) RETURNING *)
SELECT pg_temp.verify('B editing A affects zero rows',count(*)=0) FROM changed;
SELECT pg_temp.t6('denied duplicate and wrong actor','{5}','{1,2}');
INSERT INTO ratings(user_id,work_id,stars) VALUES (2,1,3);
SELECT pg_temp.t6('2','{5,3}','{1,2}');
UPDATE ratings SET stars=1 WHERE user_id=1 AND work_id=1;
SELECT pg_temp.t6('3','{1,3}','{2,1}');
DELETE FROM ratings WHERE user_id=2 AND work_id=1;
SELECT pg_temp.t6('4','{1}','{2,1}');
DELETE FROM ratings WHERE user_id=1 AND work_id=1;
SELECT pg_temp.t6('5','{}','{2}');
SELECT pg_temp.verify('source, tags and reviews retained after last deletion',
    (SELECT value=7.5 FROM source_ratings WHERE snapshot_id=1) AND
    (SELECT count(*)=2 FROM work_tags WHERE snapshot_id=1) AND
    (SELECT count(*)=3 FROM reviews WHERE work_id=1) AND NOT EXISTS (SELECT FROM rating_history));

INSERT INTO ratings(user_id,work_id,stars) VALUES (1,1,4),(2,1,4);
SELECT pg_temp.t6('equal votes','{4,4}','{1,2}');
SELECT pg_temp.verify('unsafe join produces 12 rows', count(*)=12)
FROM ratings JOIN reviews USING(work_id) JOIN source_snapshots USING(work_id)
JOIN work_tags USING(snapshot_id) WHERE work_id=1;
INSERT INTO reviews(user_id,work_id,body) VALUES (3,1,'extra');
SELECT pg_temp.t6('extra review','{4,4}','{1,2}');
DELETE FROM reviews WHERE body='extra';
DELETE FROM ratings WHERE work_id=1;
INSERT INTO ratings(user_id,work_id,stars) VALUES (1,1,5),(2,1,5),(3,1,1);
SELECT pg_temp.t6('11/3','{5,5,1}','{2,1}');
DELETE FROM ratings;

-- D04: remove one item, then a whole list. P2's independent recommendation survives.
INSERT INTO playlists(owner_id,name,description) VALUES (1,'P1','one'),(1,'P2','two');
INSERT INTO list_items VALUES (1,1,'weekend'),(1,2,'only here'),(2,1,'again');
SELECT pg_temp.reject('T5 duplicate item','list_items',
    $$INSERT INTO list_items VALUES (1,1,'replace')$$,'23505','list_items_pkey');
DELETE FROM list_items WHERE playlist_id=1 AND work_id=1;
SELECT pg_temp.verify('T7a remove P1/X only', count(*)=2 AND
    bool_and((playlist_id,work_id) IN ((1,2),(2,1)))) FROM list_items;
INSERT INTO list_items VALUES (1,1,'weekend');
DELETE FROM playlists WHERE playlist_id=1;
SELECT pg_temp.verify('T7a P2 keeps X, recommendation, X and Y both exist',
    (SELECT count(*)=2 FROM works) AND (SELECT count(*)=1 AND min(playlist_id)=2 FROM playlists)
    AND (SELECT count(*)=1 AND min(playlist_id)=2 AND min(work_id)=1
         AND min(recommendation)='again' FROM list_items));

INSERT INTO work_statuses(user_id,work_id,status) VALUES (1,1,'想看');
UPDATE work_statuses SET status='在看' WHERE user_id=1 AND work_id=1;
UPDATE work_statuses SET status='看过' WHERE user_id=1 AND work_id=1;
INSERT INTO review_likes VALUES (2,1),(3,1),(2,2);
SELECT pg_temp.reject('T5 duplicate like','review_likes',
    'INSERT INTO review_likes VALUES (2,1)','23505','review_likes_pkey');
SELECT pg_temp.verify('T7b two users like C1, C2 separate',
    (SELECT count(*)=2 FROM review_likes WHERE review_id=1) AND
    (SELECT count(*)=1 FROM review_likes WHERE review_id=2));
DELETE FROM review_likes WHERE user_id=3 AND review_id=1;
DELETE FROM review_likes WHERE user_id=3 AND review_id=1;
SELECT pg_temp.verify('T7b repeat unlike safe',count(*)=1 AND min(user_id)=2)
FROM review_likes WHERE review_id=1;
INSERT INTO ratings(user_id,work_id,stars) VALUES (1,1,5);
UPDATE ratings SET stars=5 WHERE user_id=1 AND work_id=1;
SELECT pg_temp.verify('same stars keep version', NOT EXISTS(SELECT FROM rating_history)
    AND (SELECT publication_seq=version_seq FROM ratings));
SELECT pg_temp.reject('bad edit rolls back','ratings',
    'UPDATE ratings SET stars=6 WHERE user_id=1 AND work_id=1','23514','ratings_stars_check');
SELECT pg_temp.verify('no archive left by failed edit',NOT EXISTS (SELECT FROM rating_history));
UPDATE ratings SET stars=3 WHERE user_id=1 AND work_id=1;
SELECT pg_temp.reject('history cannot be overwritten','rating_history',
    'UPDATE rating_history SET stars=4','23514','protected_write');
DELETE FROM ratings WHERE work_id=1;
SELECT pg_temp.verify('D04 rating removed only',NOT EXISTS (SELECT FROM rating_history)
    AND (SELECT count(*)=3 FROM reviews) AND (SELECT count(*)=2 FROM review_likes)
    AND (SELECT status='看过' FROM work_statuses));
UPDATE reviews SET body='edited C1' WHERE review_id=1;
DELETE FROM reviews WHERE review_id=1;
SELECT pg_temp.verify('D04 C1 history and its like gone, C2 like and status remain',
    NOT EXISTS (SELECT FROM review_history) AND (SELECT count(*)=2 FROM reviews)
    AND (SELECT count(*)=1 AND min(review_id)=2 FROM review_likes)
    AND (SELECT status='看过' FROM work_statuses));

-- Current follows expose all live publications exactly once.
CREATE TEMP VIEW feed AS
WITH live AS (
    SELECT user_id,work_id,created_at,publication_seq,version_seq,stars::text AS val,'rating' AS kind
    FROM ratings
    UNION ALL
    SELECT user_id,work_id,created_at,publication_seq,version_seq,body,'review' FROM reviews
)
SELECT p.follower_id,l.* FROM live l JOIN follow_periods p ON p.followed_id=l.user_id
WHERE p.end_seq IS NULL;

INSERT INTO follow_periods(follower_id,followed_id) VALUES (1,2);
SELECT pg_temp.verify('A follows B, B does not follow A, backfill C3',
    (SELECT count(*)=1 AND min(follower_id)=1 AND min(followed_id)=2 FROM follow_periods)
    AND (SELECT array_agg(val) = ARRAY['C3'] FROM feed WHERE follower_id=1));
SELECT pg_temp.reject('T5 duplicate follow','follow_periods',
    'INSERT INTO follow_periods(follower_id,followed_id) VALUES (1,2)','23505','one_open_follow');
SELECT pg_temp.reject('T5 self follow','follow_periods',
    'INSERT INTO follow_periods(follower_id,followed_id) VALUES (1,1)','23514','no_self_follow');
SELECT pg_temp.reject('D07 no delete','follow_periods',
    'DELETE FROM follow_periods WHERE follower_id=1','23514','protected_write');
SELECT pg_temp.reject('D07 no spurious close','follow_periods',
    'UPDATE follow_periods SET followed_id=3 WHERE follower_id=1','23514','protected_write');
INSERT INTO follow_periods(follower_id,followed_id) VALUES (2,1);
SELECT pg_temp.verify('mutual follow',count(*)=2) FROM follow_periods WHERE end_seq IS NULL;

INSERT INTO ratings(user_id,work_id,stars) VALUES (2,1,4);
INSERT INTO reviews(user_id,work_id,body) VALUES (2,1,'first');
CREATE TEMP TABLE original AS SELECT * FROM feed WHERE follower_id=1 AND val <> 'C3';
UPDATE ratings SET stars=5 WHERE user_id=2 AND work_id=1;
UPDATE reviews SET body='at close' WHERE body='first';
SELECT pg_temp.verify('open period sees edits in original positions',count(*)=2
    AND bool_and(o.created_at=f.created_at AND o.version_seq=o.publication_seq AND o.version_seq<f.version_seq)
    AND array_agg(f.val ORDER BY f.publication_seq)=ARRAY['5','at close'])
FROM original o JOIN feed f USING(publication_seq);
UPDATE follow_periods SET end_seq=DEFAULT WHERE follower_id=1 AND followed_id=2 AND end_seq IS NULL;
SELECT pg_temp.verify('B follows A after A unfollows B',count(*)=1 AND min(follower_id)=2)
FROM follow_periods WHERE end_seq IS NULL;
SELECT pg_temp.reject('D07 no reopen','follow_periods',
    'UPDATE follow_periods SET end_seq=NULL WHERE follower_id=1','23514','generated_period');
UPDATE ratings SET stars=3 WHERE user_id=2 AND work_id=1;
UPDATE reviews SET body='gap edit' WHERE body='at close';
INSERT INTO reviews(user_id,work_id,body) VALUES (2,1,'gap publication');
SELECT pg_temp.verify('unfollow hides all',
    count(*)=0) FROM feed WHERE follower_id=1;
INSERT INTO follow_periods(follower_id,followed_id) VALUES (1,2);
SELECT kind,publication_seq,version_seq,val AS visible,avg_stars AS live_average
FROM feed JOIN work_rating_stats USING(work_id) WHERE follower_id=1 ORDER BY publication_seq;
SELECT pg_temp.verify('D07 fresh 3, gap content included',
    (SELECT avg_stars=3 AND rating_count=1 FROM work_rating_stats WHERE work_id=1)
    AND (SELECT body='gap edit' FROM reviews WHERE publication_seq=
         (SELECT publication_seq FROM original WHERE kind='review'))
    AND (SELECT array_agg(val ORDER BY publication_seq)=ARRAY['C3','3','gap edit','gap publication'] FROM feed WHERE follower_id=1));
DELETE FROM ratings WHERE user_id=2 AND work_id=1;
DELETE FROM reviews WHERE body='gap edit';
SELECT pg_temp.verify('D07 deleted publications gone even in closed period',
    (SELECT array_agg(val ORDER BY publication_seq)=ARRAY['C3','gap publication'] FROM feed WHERE follower_id=1) AND NOT EXISTS (SELECT FROM rating_history)
    AND NOT EXISTS (SELECT FROM review_history));
UPDATE follow_periods SET end_seq=DEFAULT WHERE follower_id=1 AND followed_id=2 AND end_seq IS NULL;
INSERT INTO ratings(user_id,work_id,stars) VALUES (2,1,2);
INSERT INTO follow_periods(follower_id,followed_id) VALUES (1,2);
SELECT pg_temp.verify('gap rerating visible after refollow',EXISTS (SELECT FROM feed WHERE follower_id=1 AND val='2'));
DELETE FROM ratings WHERE user_id=2 AND work_id=1;
INSERT INTO reviews(user_id,work_id,body) VALUES (2,1,'repost');
INSERT INTO ratings(user_id,work_id,stars) VALUES (2,1,1);
SELECT pg_temp.verify('fresh IDs and no retargeting',count(*)=2
    AND min(publication_seq)>(SELECT max(publication_seq) FROM original)
    AND array_agg(val ORDER BY publication_seq)=ARRAY['repost','1'])
FROM feed WHERE follower_id=1 AND val IN ('repost','1');
INSERT INTO reviews(user_id,work_id,body) VALUES (2,1,'last');
-- Force equal timestamps in a query projection, never rewrite protected clocks.
WITH tied AS (
    SELECT timestamp '2026-01-01' AS t, publication_seq, val FROM feed WHERE follower_id=1
), recent AS (
    SELECT * FROM tied ORDER BY t DESC,publication_seq DESC LIMIT 2
)
SELECT pg_temp.verify('D07 same-time projection, latest two in ascending order, cursor excludes boundary',
    (SELECT array_agg(val ORDER BY t,publication_seq)=ARRAY['1','last'] FROM recent)
    AND (SELECT array_agg(val ORDER BY publication_seq)=ARRAY['C3','gap publication','repost'] FROM tied
         WHERE (t,publication_seq)<(SELECT t,publication_seq FROM recent ORDER BY t,publication_seq LIMIT 1)));

-- Separate ranking fixture. 4.8=24/5, 4.6=23/5, 4.05=81/20, 4.04=101/25.
DELETE FROM ratings;
INSERT INTO users(username,password_hash,nickname)
SELECT 'test'||s,'synthetic','test' FROM generate_series(1,25) s;
INSERT INTO works(site,subject_id)
SELECT 'douban_movie',s::text FROM generate_series(102,106) s;
INSERT INTO ratings(user_id,work_id,stars)
SELECT u.user_id,w.work_id,4+(u.seq<=w.extras)::int
FROM (SELECT user_id,row_number() OVER (ORDER BY user_id) seq FROM users) u
JOIN (VALUES (1,5,4),(2,5,4),(3,5,3),(4,1,0),(5,25,1),(6,20,1)) w(work_id,n,extras)
ON u.seq<=w.n;
SELECT * FROM board ORDER BY rank_no,work_id;
SELECT pg_temp.verify('D05 ranks 1,1,3 then half-up 4.05, 4.04 above 4.00 and 7 excluded',
    array_agg(rank_no ORDER BY rank_no,work_id)=ARRAY[1,1,3,4,5,6]::bigint[]
    AND array_agg(work_id ORDER BY rank_no,work_id)=ARRAY[1,2,3,6,5,4]::bigint[]
    AND array_agg(display_stars ORDER BY rank_no,work_id)=ARRAY[4.8,4.8,4.6,4.1,4.0,4.0]
    AND array_agg(avg_stars ORDER BY rank_no,work_id)=ARRAY[4.8,4.8,4.6,4.05,4.04,4.00])
FROM board;
SELECT 'PASS P05A SQL checks complete';
