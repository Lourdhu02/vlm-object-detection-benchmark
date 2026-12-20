import boxbench
from boxbench.errors import (
    BoxbenchError,
    CacheSchemaError,
    ConfigError,
    DatasetError,
    UsageError,
)


def test_version_is_a_non_empty_string() -> None:
    assert isinstance(boxbench.__version__, str)
    assert boxbench.__version__


def test_error_exit_codes_follow_the_cli_spec() -> None:
    assert BoxbenchError.exit_code == 1
    assert UsageError.exit_code == 2
    assert DatasetError.exit_code == 3
    assert ConfigError.exit_code == 4
    assert CacheSchemaError.exit_code == 7
