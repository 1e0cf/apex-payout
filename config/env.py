from pathlib import Path

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent
APPS_DIR = BASE_DIR / "apexpayout"


def env_to_enum(enum_cls, value):
    """Helper to convert env string to Enum"""
    for x in enum_cls:
        if x.value == value:
            return x
    raise ValueError(f"Env value {value!r} could not be found in {enum_cls!r}")
