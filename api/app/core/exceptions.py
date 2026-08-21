# Domain level errors, kept free of any HTTP status code so services
# stay usable outside of a web request context, for example from tests
# or a future CLI. Routers are the only place that translates these
# into actual HTTP responses.


class EmailAlreadyRegisteredError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class WidgetNotFoundError(Exception):
    pass