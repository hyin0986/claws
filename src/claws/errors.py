class CLAWSBaseError(Exception): ...


class YAMLError(CLAWSBaseError): ...


class DiscoveryServerError(CLAWSBaseError): ...


class UnpackerError(CLAWSBaseError): ...


class AsyncRougeClientError(CLAWSBaseError):
    """Base exception for the asynchronous Rogue client."""


class AsyncRougeTimeoutError(AsyncRougeClientError, TimeoutError):
    """Raised when a Rogue request times out."""


class AsyncRougeREQError(AsyncRougeClientError): ...


class AsyncRougeSUBError(AsyncRougeClientError): ...
