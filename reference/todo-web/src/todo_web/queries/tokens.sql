-- :name create_token :one
INSERT INTO api_tokens (user_id, name, token_hash, scopes, created_at, expires_at, last_used_at)
VALUES (:user_id, :name, :token_hash, :scopes, :created_at, :expires_at, NULL)
RETURNING id, user_id, name, token_hash, scopes, created_at, expires_at, last_used_at;

-- :name token_user :one
SELECT t.id AS token_id, t.scopes, t.expires_at,
       u.id, u.email, u.password_hash, u.created_at
FROM api_tokens AS t
JOIN users AS u ON u.id = t.user_id
WHERE t.token_hash = :token_hash;

-- :name touch_token :affected
UPDATE api_tokens
SET last_used_at = :now
WHERE id = :token_id;

-- :name list_tokens :many
SELECT id, user_id, name, token_hash, scopes, created_at, expires_at, last_used_at
FROM api_tokens
WHERE user_id = :user_id
ORDER BY id DESC;

-- :name revoke_token :affected
DELETE FROM api_tokens
WHERE id = :token_id AND user_id = :user_id;
