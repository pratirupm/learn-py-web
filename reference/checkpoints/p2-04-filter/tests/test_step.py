from checkpoint import Task, TaskFilter, filter_tasks


def test_filters_select_active_and_done() -> None:
    active = Task(id=1, user_id=1, title="one", done=False, created_at=1)
    done = Task(id=2, user_id=1, title="two", done=True, created_at=2)
    tasks = [active, done]
    assert filter_tasks(tasks, TaskFilter.active) == [active]
    assert filter_tasks(tasks, TaskFilter.done) == [done]
    assert filter_tasks(tasks, TaskFilter.all) == tasks
