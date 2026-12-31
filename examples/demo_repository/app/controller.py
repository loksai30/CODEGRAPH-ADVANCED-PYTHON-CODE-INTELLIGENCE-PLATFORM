from auth.session import login_user as authenticate


def handle_login(token: str) -> bool:
    return authenticate(token)


def unrelated_operation() -> str:
    return "not part of authentication impact"


def main() -> None:
    handle_login("demo-token")


if __name__ == "__main__":
    main()
