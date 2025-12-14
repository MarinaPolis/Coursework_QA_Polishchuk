import pytest
from unittest.mock import MagicMock
from repositories import GoodsRepository, OrdersRepository
import schemas
import models

# GOODS LOGIC

def test_CreateGoods_ValidPrice_SavesToDatabase(mock_deps):
    """
    <summary>
    Positive Test: Successfully creating a product within price limits.
    Expected result: Object is saved to the database with correct price.
    </summary>
    """
    # Arrange
    db, logger, config = mock_deps
    repo = GoodsRepository(db, logger, config)
    dto = schemas.GoodsCreateDTO(name="Valid Item", price=500.0, quantity_in_stock=10)

    # Act
    result = repo.create_goods(dto)

    # Assert
    assert result.price == 500.0
    db.add.assert_called_once()  # Saved to DB


def test_UpdateGoods_PriceExceedsLimit_ThrowsValueError(mock_deps):
    """
    <summary>
    Negative Test: Updating existing product with invalid price.
    </summary>
    """
    # Arrange
    db, logger, config = mock_deps
    repo = GoodsRepository(db, logger, config)
    existing_goods = models.Goods(id="g1", price=100.0)
    update_dto = schemas.GoodsUpdateDTO(price=20000.0) # Invalid

    # Act & Assert
    with pytest.raises(ValueError, match="exceeds limit"):
        repo.update_goods(existing_goods, update_dto)


# ORDERS LOGIC

def test_CreateOrder_ValidOrder_ReducesStockQuantity(mock_deps):
    """
    <summary>
    Positive Test: Order creation reduces stock correctly.
    </summary>
    """
    # Arrange
    db, logger, config = mock_deps
    repo = OrdersRepository(db, logger, config)
    
    # Stock: 100, Price: 100
    mock_goods = models.Goods(id="g1", price=100.0, quantity_in_stock=100)
    db.query.return_value.filter.return_value.first.return_value = mock_goods

    order_dto = schemas.OrderCreateDTO(
        customer_name="John", 
        items=[schemas.OrderItemCreateDTO(goods_id="g1", quantity=5)]
    )

    # Act
    repo.create_order(order_dto)

    # Assert
    assert mock_goods.quantity_in_stock == 95  # 100 - 5

def test_CreateOrder_TotalValueBelowMinimum_ThrowsValueError(mock_deps):
    """
    <summary>
    Negative Test: Total order value is below minimum (50.0).
    </summary>
    """
    # Arrange
    db, logger, config = mock_deps
    repo = OrdersRepository(db, logger, config)
    
    # Cheap item: $10
    mock_goods = models.Goods(id="g1", price=10.0, quantity_in_stock=100)
    db.query.return_value.filter.return_value.first.return_value = mock_goods

    # Buying 1 item ($10 total < $50 min)
    order_dto = schemas.OrderCreateDTO(
        customer_name="Cheapskate", 
        items=[schemas.OrderItemCreateDTO(goods_id="g1", quantity=1)]
    )

    # Act & Assert
    with pytest.raises(ValueError, match="below minimum allowed"):
        repo.create_order(order_dto)

def test_CreateOrder_InsufficientStock_ThrowsValueError(mock_deps):
    """
    <summary>
    Negative Test: Requesting more items than available in stock.
    </summary>
    """
    # Arrange
    db, logger, config = mock_deps
    repo = OrdersRepository(db, logger, config)
    
    # Stock: 2
    mock_goods = models.Goods(id="g1", price=100.0, quantity_in_stock=2)
    db.query.return_value.filter.return_value.first.return_value = mock_goods

    # Buying 5
    order_dto = schemas.OrderCreateDTO(
        customer_name="Greedy", 
        items=[schemas.OrderItemCreateDTO(goods_id="g1", quantity=5)]
    )

    # Act & Assert
    with pytest.raises(ValueError, match="Not enough stock"):
        repo.create_order(order_dto)
def test_CreateOrder_BuyLastItem_SetsStockToZero(mock_deps):
    """
    <summary>
    Boundary Case: Buying the entire remaining stock.
    Expected result: Stock quantity becomes 0, no error thrown.
    </summary>
    """
    # Arrange
    db, logger, config = mock_deps
    repo = OrdersRepository(db, logger, config)

    goods = models.Goods(id="g1", price=100.0, quantity_in_stock=5)
    db.query.return_value.filter.return_value.first.return_value = goods

    dto = schemas.OrderCreateDTO(
        customer_name="LastBuyer", 
        items=[schemas.OrderItemCreateDTO(goods_id="g1", quantity=5)]
    )
    # Act
    repo.create_order(dto)
    # Assert
    assert goods.quantity_in_stock == 0