class AppException(Exception):
    def __init__(
        self,
        message: str,
        code: str,
        status_code: int = 400,
        field: str | None = None,
    ):
        super().__init__(message)

        self.message = message
        self.code = code
        self.status_code = status_code
        self.field = field