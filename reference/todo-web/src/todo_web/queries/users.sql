-- :name create_user :one
INSERT INTO users (email, password_hash, created_at)
VALUES (:email, :password_hash, :created_at)
RETURNING id, email, password_hash, created_at;

-- :name user_by_email :one
SELECT id, email, password_hash, created_at
FROM users
WHERE email = :email;

-- :name user_by_id :one
SELECT id, email, password_hash, created_at
FROM users
WHERE id = :user_id;

-- :name update_password :affected
UPDATE users
SET password_hash = :password_hash
WHERE id = :user_id;

-- :name real_user_count :scalar
SELECT COUNT(*)
FROM users
WHERE email <> 'legacy@localhost';

-- :name legacy_user :one
SELECT id, email, password_hash, created_at
FROM users
WHERE email = 'legacy@localhost';

-- :name move_tasks :affected
UPDATE tasks
SET user_id = :new_user_id
WHERE user_id = :old_user_id;

-- :name delete_user :affected
DELETE FROM users
WHERE id = :user_id;
