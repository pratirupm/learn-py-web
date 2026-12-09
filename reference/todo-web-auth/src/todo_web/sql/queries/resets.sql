-- :name create_reset :insert
INSERT INTO password_resets (user_id, token_hash, created_at, expires_at)
VALUES (:user_id, :token_hash, :created_at, :expires_at);

-- :name reset_by_hash :one
SELECT id, user_id, token_hash, created_at, expires_at, used_at
FROM password_resets
WHERE token_hash = :token_hash;

-- :name consume_reset :affected
UPDATE password_resets
SET used_at = :used_at
WHERE id = :reset_id AND used_at IS NULL AND expires_at > :now;

-- :name invalidate_user_resets :affected
UPDATE password_resets
SET used_at = :now
WHERE user_id = :user_id AND used_at IS NULL;

-- :name mark_reset_used :affected
UPDATE password_resets
SET used_at = :used_at
WHERE id = :reset_id;

-- :name delete_expired_resets :affected
DELETE FROM password_resets
WHERE expires_at <= :now;
