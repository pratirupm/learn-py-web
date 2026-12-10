from checkpoint import Task, task_counts


def test_counts_are_one_row() -> None:
    tasks = [
        Task(id=1, user_id=1, title="one", done=False, created_at=1),
        Task(id=2, user_id=1, title="two", done=True, created_at=2),
    ]
    assert task_counts(tasks) == (2, 1, 1)
