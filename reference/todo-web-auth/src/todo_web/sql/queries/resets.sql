-- :name create_reset :insert
INSERT INTO password_resets (user_id, token_hash, created_at, expires_at)
VALUES (:user_id, :token_hash, :created_at, :expires_at);

-- :name reset_by_hash :one
SELECT id, user_id, token_hash, created_at, expires_at, used_at
FROM password_resets
WHERE token_hash = :token_hash;

-- :name mark_reset_used :affected
UPDATE password_resets
SET used_at = :used_at
WHERE id = :reset_id;

-- :name delete_expired_resets :affected
DELETE FROM password_resets
WHERE expires_at <= :now;
