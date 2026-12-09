-- :name list_todos :many
SELECT id, title, done, created_at
FROM todos
WHERE (:done IS NULL OR done = :done)
ORDER BY id DESC;

-- :name count_todos :scalar
SELECT COUNT(*)
FROM todos
WHERE (:done IS NULL OR done = :done);

-- :name get_todo :one
SELECT id, title, done, created_at
FROM todos
WHERE id = :todo_id;

-- :name create_todo :insert
INSERT INTO todos (title, created_at)
VALUES (:title, :created_at);

-- :name toggle_todo :affected
UPDATE todos
SET done = 1 - done
WHERE id = :todo_id;

-- :name delete_todo :affected
DELETE FROM todos
WHERE id = :todo_id;

-- :name update_todo :affected
UPDATE todos
SET title = :title
WHERE id = :todo_id;
