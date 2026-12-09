from checkpoint import create_result

def test_form() -> None:
    assert create_result("milk") == ("redirect", "/")
    assert create_result("   ")[0] == "error"
