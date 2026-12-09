-- :name list_todos :many
SELECT id, user_id, title, category, done, created_at
FROM todos
WHERE user_id = :user_id AND (:done IS NULL OR done = :done)
ORDER BY id DESC;

-- :name count_todos :scalar
SELECT COUNT(*)
FROM todos
WHERE user_id = :user_id AND (:done IS NULL OR done = :done);

-- :name todo_counts :one
SELECT COUNT(*) AS total,
       COALESCE(SUM(done = 0), 0) AS active,
       COALESCE(SUM(done = 1), 0) AS done
FROM todos
WHERE user_id = :user_id;

-- :name get_todo :one
SELECT id, user_id, title, category, done, created_at
FROM todos
WHERE id = :todo_id AND user_id = :user_id;

-- :name create_todo :insert
INSERT INTO todos (user_id, title, category, created_at)
VALUES (:user_id, :title, :category, :created_at);

-- :name toggle_todo :affected
UPDATE todos
SET done = 1 - done
WHERE id = :todo_id AND user_id = :user_id;

-- :name delete_todo :affected
DELETE FROM todos
WHERE id = :todo_id AND user_id = :user_id;

-- :name update_todo :affected
UPDATE todos
SET title = :title, category = :category
WHERE id = :todo_id AND user_id = :user_id;
