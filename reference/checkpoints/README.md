# Behavior checkpoints

Each directory is a small snapshot of one app behavior. The snapshot contains
`src/checkpoint.py` and `tests/test_step.py`. The test imports `checkpoint`; the
runner points `PYTHONPATH` at the previous snapshot's `src` and then at the
current snapshot's `src`.

The test must fail on the previous snapshot and pass on its own. The snapshots
are behavior-sized, not full copies of the app; the final app lives in
`reference/todo-web/`.

Run them from the repository root:

```console
$ bun run checkpoints
```
