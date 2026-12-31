from .token import verify_token as check_token


def login_user(token: str) -> bool:
    return check_token(token)


def refresh_session(token: str) -> bool:
    return check_token(token)


class SessionBase:
    def active(self) -> bool:
        return True


class Session(SessionBase):
    def validate(self) -> bool:
        return self.active() and check_token("demo-session")

    def nested_example(self) -> bool:
        def inner() -> bool:
            return self.validate()

        return inner()


async def async_login(token: str) -> bool:
    return login_user(token)
