class BoxbenchError(Exception):
    exit_code = 1


class UsageError(BoxbenchError):
    exit_code = 2


class DatasetError(BoxbenchError):
    exit_code = 3


class ConfigError(BoxbenchError):
    exit_code = 4


class CacheSchemaError(BoxbenchError):
    exit_code = 7
