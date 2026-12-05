# -*- coding: utf-8 -*-
"""兼容层：旧代码（test_m1.py 等）仍从这里 import；新人设请用 personas.py"""
from personas import PERSONAS  # noqa: F401

SYSTEM_PROMPT = PERSONAS["shangyang"]["system"]
OPENING_MESSAGE = PERSONAS["shangyang"]["opening"]
