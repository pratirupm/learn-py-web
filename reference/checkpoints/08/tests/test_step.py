from checkpoint import Store

def test_toggle_delete() -> None:
    store = Store()
    todo_id = store.create("milk")
    assert store.toggle(todo_id) == 1
    assert store.delete(todo_id) == 1
