-- :name list_tasks :many
SELECT id, user_id, title, category, done, created_at
FROM tasks
WHERE user_id = :user_id
  AND (:done IS NULL OR done = :done)
ORDER BY id DESC;

-- :name get_task :one
SELECT id, user_id, title, category, done, created_at
FROM tasks
WHERE id = :task_id AND user_id = :user_id;

-- :name create_task :one
INSERT INTO tasks (user_id, title, category, done, created_at)
VALUES (:user_id, :title, :category, 0, :created_at)
RETURNING id, user_id, title, category, done, created_at;

-- :name update_task :one
UPDATE tasks
SET title = :title, category = :category
WHERE id = :task_id AND user_id = :user_id
RETURNING id, user_id, title, category, done, created_at;

-- :name toggle_task :one
UPDATE tasks
SET done = 1 - done
WHERE id = :task_id AND user_id = :user_id
RETURNING id, user_id, title, category, done, created_at;

-- :name delete_task :affected
DELETE FROM tasks
WHERE id = :task_id AND user_id = :user_id;

-- :name task_counts :one
SELECT COUNT(*) AS total,
       COALESCE(SUM(done = 0), 0) AS active,
       COALESCE(SUM(done = 1), 0) AS done
FROM tasks
WHERE user_id = :user_id;
