import pytest
from scripts.export_import_sql import literal

def test_sql_literals_are_escaped():
    assert literal(None)=='NULL'
    assert literal(42)=='42'
    assert literal("O'Neil\\manual")=="E'O''Neil\\\\manual'"
    with pytest.raises(ValueError): literal('bad\x00text')
