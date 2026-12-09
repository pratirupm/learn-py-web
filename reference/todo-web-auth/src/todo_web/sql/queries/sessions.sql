-- :name create_session :insert
INSERT INTO sessions (user_id, token_hash, created_at, expires_at)
VALUES (:user_id, :token_hash, :created_at, :expires_at);

-- :name session_by_hash :one
SELECT id, user_id, token_hash, created_at, expires_at
FROM sessions
WHERE token_hash = :token_hash;

-- :name delete_session :affected
DELETE FROM sessions
WHERE token_hash = :token_hash;

-- :name delete_user_sessions :affected
DELETE FROM sessions
WHERE user_id = :user_id;

-- :name delete_expired_sessions :affected
DELETE FROM sessions
WHERE expires_at <= :now;
