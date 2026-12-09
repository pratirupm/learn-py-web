-- :name list_todos :many
SELECT id, user_id, title, done, created_at
FROM todos
WHERE user_id = :user_id AND (:done IS NULL OR done = :done)
ORDER BY id DESC;

-- :name count_todos :scalar
SELECT COUNT(*)
FROM todos
WHERE user_id = :user_id AND (:done IS NULL OR done = :done);

-- :name get_todo :one
SELECT id, user_id, title, done, created_at
FROM todos
WHERE id = :todo_id AND user_id = :user_id;

-- :name create_todo :insert
INSERT INTO todos (user_id, title, created_at)
VALUES (:user_id, :title, :created_at);

-- :name toggle_todo :affected
UPDATE todos
SET done = 1 - done
WHERE id = :todo_id AND user_id = :user_id;

-- :name delete_todo :affected
DELETE FROM todos
WHERE id = :todo_id AND user_id = :user_id;

-- :name update_todo :affected
UPDATE todos
SET title = :title
WHERE id = :todo_id AND user_id = :user_id;
