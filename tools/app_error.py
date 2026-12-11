# -*- coding: utf-8 -*-


class AppError(Exception):
    """An answer the photo app understands: {message, error_code, detail}."""

    def __init__(self, message, error_code='base_api_exception', status=400):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status = status
