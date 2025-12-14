import pytest
from repositories import GoodsRepository, OrdersRepository
import schemas
import models

class TestBusinessRules:
    """Testing business logic configuration constraints."""

    # --- GOODS TESTS ---

    def test_CreateGoods_PriceWithinLimit_AddsToDatabase(self, mock_deps):
        """
        <summary>
        Verify creating a product with a price within allowed limits.
        Expected result: Successfully adds to database.
        </summary>
        """
        # Arrange
        db, logger, config = mock_deps
        repo = GoodsRepository(db, logger, config)
        dto = schemas.GoodsCreateDTO(name="Valid", price=5000.0, quantity_in_stock=5)

        # Act
        repo.create_goods(dto)

        # Assert
        db.add.assert_called()

    def test_CreateGoods_PriceEqualsMaxLimit_AddsToDatabase(self, mock_deps):
        """
        <summary>
        Verify creating a product with a price exactly at the maximum limit (Boundary value).
        Expected result: Successfully adds to database.
        </summary>
        """
        # Arrange
        db, logger, config = mock_deps
        repo = GoodsRepository(db, logger, config)
        dto = schemas.GoodsCreateDTO(name="Max Price", price=10000.0, quantity_in_stock=1)
        # Act
        repo.create_goods(dto)
        # Assert
        db.add.assert_called()

    def test_CreateGoods_PriceExceedsLimit_ThrowsValueError(self, mock_deps):
        """
        <summary>
        Verify error handling when product price exceeds the maximum limit.
        Expected result: Throws ValueError.
        </summary>
        """
        # Arrange
        db, logger, config = mock_deps
        repo = GoodsRepository(db, logger, config)
        dto = schemas.GoodsCreateDTO(name="Too Expensive", price=10000.01, quantity_in_stock=1)

        # Act
        with pytest.raises(ValueError, match="exceeds maximum allowed limit"):
            repo.create_goods(dto)
        # Assert
        db.add.assert_not_called()

    # ORDERS TESTS

    def test_CreateOrder_TotalValueBelowMinimum_ThrowsValueError(self, mock_deps):
        """
        <summary>
        Verify error handling when total order value is below the allowed minimum.
        Expected result: Throws ValueError.
        </summary>
        """
        # Arrange
        db, logger, config = mock_deps
        repo = OrdersRepository(db, logger, config)
        
        # Act & Assert
        goods = models.Goods(id="g1", price=10.0, quantity_in_stock=100)
        db.query.return_value.filter.return_value.first.return_value = goods

        dto = schemas.OrderCreateDTO(
            customer_name="Cheap", 
            items=[schemas.OrderItemCreateDTO(goods_id="g1", quantity=1)]
        )
        # Act & Assert
        with pytest.raises(ValueError, match="below minimum allowed"):
            repo.create_order(dto)

    def test_CreateOrder_ItemQuantityExceedsLimit_ThrowsValueError(self, mock_deps):
        """
        <summary>
        Verify error handling when the quantity of a single item exceeds the limit.
        Expected result: Throws ValueError.
        </summary>
        """
        # Arrange
        db, logger, config = mock_deps
        repo = OrdersRepository(db, logger, config)
        
        goods = models.Goods(id="g1", price=100.0, quantity_in_stock=100)
        db.query.return_value.filter.return_value.first.return_value = goods

        
        dto = schemas.OrderCreateDTO(
            customer_name="Wholesale", 
            items=[schemas.OrderItemCreateDTO(goods_id="g1", quantity=11)]
        )
        # Act & Assert
        with pytest.raises(ValueError, match="Quantity 11 exceeds limit of 10 items per goods"):
            repo.create_order(dto)