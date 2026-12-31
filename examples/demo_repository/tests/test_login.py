from app.controller import handle_login
from auth.session import login_user


def test_login_flow() -> None:
    assert handle_login("demo-token")
    assert login_user("demo-token")
