-- :name create_reset :one
INSERT INTO password_resets (user_id, token_hash, created_at, expires_at, used_at)
VALUES (:user_id, :token_hash, :created_at, :expires_at, NULL)
RETURNING id, user_id, token_hash, created_at, expires_at, used_at;

-- :name reset_by_hash :one
SELECT r.id AS reset_id, r.expires_at, r.used_at,
       u.id, u.email, u.password_hash, u.created_at
FROM password_resets AS r
JOIN users AS u ON u.id = r.user_id
WHERE r.token_hash = :token_hash;

-- :name use_reset :affected
UPDATE password_resets
SET used_at = :used_at
WHERE id = :reset_id AND used_at IS NULL;

-- :name delete_user_resets :affected
DELETE FROM password_resets
WHERE user_id = :user_id;

-- :name delete_expired_resets :affected
DELETE FROM password_resets
WHERE expires_at <= :now;
