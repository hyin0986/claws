class CLAWSBaseError(Exception): ...


class YAMLError(CLAWSBaseError): ...


class DiscoveryServerError(CLAWSBaseError): ...


class UnpackerError(CLAWSBaseError): ...


class AsyncRogueClientError(CLAWSBaseError):
    """Base exception for the asynchronous Rogue client."""


class AsyncRogueTimeoutError(AsyncRogueClientError, TimeoutError):
    """Raised when a Rogue request times out."""


class AsyncRogueREQError(AsyncRogueClientError): ...


class AsyncRogueSUBError(AsyncRogueClientError): ...


class IOError(CLAWSBaseError): ...


class SerializerError(IOError): ...


class OutputError(IOError): ...
