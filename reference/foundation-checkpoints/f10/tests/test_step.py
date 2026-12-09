import threading
from checkpoint import Counter, double_all

def test_concurrency() -> None:
    counter = Counter()
    threads = [threading.Thread(target=counter.add_many, args=(1000,)) for _ in range(2)]
    for thread in threads: thread.start()
    for thread in threads: thread.join()
    assert counter.value == 2000
    assert sorted(double_all([1, 2, 3])) == [2, 4, 6]
