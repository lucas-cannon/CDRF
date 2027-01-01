import pytest

from waiting import reason


def pytest_collection_modifyitems(items):
    for item in items:
        why = reason(item.path.stem, getattr(item, "originalname", item.name))
        if why:
            item.add_marker(pytest.mark.skip(reason=why))
