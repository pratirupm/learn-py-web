-- :name create_user :insert
INSERT INTO users (email, password_hash, created_at)
VALUES (:email, :password_hash, :created_at);

-- :name user_by_email :one
SELECT id, email, password_hash, created_at
FROM users
WHERE email = :email;

-- :name user_by_id :one
SELECT id, email, password_hash, created_at
FROM users
WHERE id = :user_id;

-- :name update_user_password :affected
UPDATE users
SET password_hash = :password_hash
WHERE id = :user_id;
