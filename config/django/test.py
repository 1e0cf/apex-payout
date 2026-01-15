from .base import *

# During tests, we might want to use in-memory database or faster settings
# By default, we just inherit base.
# The cache settings in base.py already handle the TESTING flag.
