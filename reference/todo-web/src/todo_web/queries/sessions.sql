-- :name create_session :one
INSERT INTO sessions (user_id, token_hash, created_at, expires_at)
VALUES (:user_id, :token_hash, :created_at, :expires_at)
RETURNING id, user_id, token_hash, created_at, expires_at;

-- :name session_user :one
SELECT u.id, u.email, u.password_hash, u.created_at
FROM sessions AS s
JOIN users AS u ON u.id = s.user_id
WHERE s.token_hash = :token_hash
  AND s.expires_at > :now;

-- :name delete_session :affected
DELETE FROM sessions
WHERE token_hash = :token_hash;

-- :name delete_user_sessions :affected
DELETE FROM sessions
WHERE user_id = :user_id;

-- :name delete_expired_sessions :affected
DELETE FROM sessions
WHERE expires_at <= :now;
