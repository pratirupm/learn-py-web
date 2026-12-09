def greet(name: str) -> str:
    if not name:
        return "Hello, stranger!"
    return f"Hello, {name}!"

def format_price(cents: int, symbol: str = "$") -> str:
    return f"{symbol}{cents / 100:.2f}"
