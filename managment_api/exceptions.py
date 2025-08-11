class BaseException(Exception):
    pass


class CloudflareParamsNotFound(BaseException):
    pass


class CloudflareSolverException(BaseException):
    pass


class CloudflareSolverTimeoutException(CloudflareSolverException):
    pass


class ReCaptchaSolverException(BaseException):
    pass


class CloudflareCookieExpiredException(BaseException):
    pass
