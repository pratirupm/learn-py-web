from checkpoint import Store

def test_store() -> None:
    store = Store()
    todo_id = store.create("milk")
    assert store.list()[0]["title"] == "milk"
    assert todo_id == 1
