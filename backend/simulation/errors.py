class RuleError(Exception):
    """A rejected command. ``code`` is stable and maps to an API error code later."""

    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code


def present[T](value: T | None, code: str, detail: str = "") -> T:
    """Return ``value``, or reject the command when it is missing."""
    if value is None:
        raise RuleError(code, detail)
    return value


def require(condition: bool, code: str, detail: str = "") -> None:
    if not condition:
        raise RuleError(code, detail)
