import os

os.environ["ROUTSET_USE_LIVE"] = "0"

import pytest

from app import prices


@pytest.fixture(autouse=True)
def demo_price_snapshot():
    prices.init_prices()
    yield
    prices.init_prices()
