import pytest
from unittest.mock import MagicMock
from main import app

@pytest.fixture
def mock_deps():
    """
    Creates isolated mock objects for Database, Logger, and Config.
    Sets standard business rules for testing:
    - Max Price: 10,000
    - Min Order Value: 50
    - Max Qty per Item: 10
    """
    db = MagicMock()
    logger = MagicMock()
    config = {
        'business_logic': {
            'max_product_price': 10000.0,
            'max_items_per_order': 10,
            'min_order_total_value': 50.0
        }
    }
    return db, logger, config

@pytest.fixture
def client():
    """Creates a Flask test client."""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client