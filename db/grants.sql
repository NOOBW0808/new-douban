-- One complete grant per line. Identifiers are quoted by scripts.local_db.
GRANT SELECT, INSERT ON works,source_snapshots,work_releases,directors,work_directors,tags,work_tags,source_ratings,source_comments TO {loader};
-- Required for SELECT FOR UPDATE. The fixed_source trigger still rejects changes.
GRANT UPDATE(subject_id) ON works TO {loader};
GRANT SELECT ON ALL TABLES IN SCHEMA public TO {app};
GRANT INSERT(username,password_hash,nickname), UPDATE(nickname) ON users TO {app};
GRANT INSERT(token_hash,user_id,expires_at), DELETE ON auth_sessions TO {app};
GRANT INSERT(user_id,work_id,status), UPDATE(status) ON work_statuses TO {app};
GRANT INSERT(user_id,work_id,stars), UPDATE(stars), DELETE ON ratings TO {app};
GRANT INSERT(user_id,work_id,body), UPDATE(body), DELETE ON reviews TO {app};
GRANT INSERT(owner_id,name,description), UPDATE(name,description), DELETE ON playlists TO {app};
GRANT INSERT(playlist_id,work_id,recommendation), UPDATE(recommendation), DELETE ON list_items TO {app};
GRANT INSERT(user_id,review_id), DELETE ON review_likes TO {app};
GRANT INSERT(follower_id,followed_id), UPDATE(end_seq) ON follow_periods TO {app};
