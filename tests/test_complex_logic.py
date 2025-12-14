import pytest
from unittest.mock import MagicMock
from repositories import OrdersRepository
import schemas
import models

class TestComplexStockLogic:
    """Testing complex logic: stock movements, returns, and transactions."""

    def test_CreateOrder_ValidOrder_ReducesStockCount(self, mock_deps):
        """
        <summary>
        Verify logic: Creating an order reduces stock quantity.
        Expected result: Stock quantity decreases by the ordered amount.
        </summary>
        """
        # Arrange
        db, logger, config = mock_deps
        repo = OrdersRepository(db, logger, config)
        
        initial_stock = 50
        buy_qty = 5
        goods = models.Goods(id="g1", price=100.0, quantity_in_stock=initial_stock)
        db.query.return_value.filter.return_value.first.return_value = goods

        dto = schemas.OrderCreateDTO(
            customer_name="User",
            items=[schemas.OrderItemCreateDTO(goods_id="g1", quantity=buy_qty)]
        )

        # Act
        repo.create_order(dto)

        # Assert
        assert goods.quantity_in_stock == 45  # 50 - 5

    def test_UpdateOrder_CancelStatus_RestocksItems(self, mock_deps):
        """
        <summary>
        Verify logic: Cancelling an order returns items to stock.
        Expected result: Stock quantity increases by the cancelled amount.
        </summary>
        """
        # Arrange
        db, logger, config = mock_deps
        repo = OrdersRepository(db, logger, config)

        goods = models.Goods(id="g1", quantity_in_stock=10)
        order_item = models.OrderItem(goods_id="g1", quantity=5)
        order = models.Order(id="o1", status="Pending", items=[order_item])

        db.query.return_value.filter.return_value.first.return_value = goods

        # Act
        repo.update_order(order, schemas.OrderUpdateDTO(status="Cancelled"))

        # Assert
        assert goods.quantity_in_stock == 15 # 10 + 5
        assert order.status == "Cancelled"

    def test_DeleteOrder_AlreadyCancelled_DoesNotRestockItems(self, mock_deps):
        """
        <summary>
        Edge Case: Deleting an ALREADY cancelled order does NOT return items twice.
        Expected result: Stock quantity remains unchanged.
        </summary>
        """
        # Arrange
        db, logger, config = mock_deps
        repo = OrdersRepository(db, logger, config)

        goods = models.Goods(id="g1", quantity_in_stock=20)
        order_item = models.OrderItem(goods_id="g1", quantity=5)
        order = models.Order(id="o1", status="Cancelled", items=[order_item])

        def side_effect(model):
            m = MagicMock()
            if model == models.Order:
                m.filter.return_value.first.return_value = order
            elif model == models.Goods:
                m.filter.return_value.first.return_value = goods
            return m
        db.query.side_effect = side_effect

        # Act
        repo.delete_order("o1")

        # Assert
        assert goods.quantity_in_stock == 20  # Склад не змінився
        db.delete.assert_called_with(order)
    def test_CreateOrder_InsufficientStock_RollsBackTransaction(self, mock_deps):
        """
        <summary>
        Complex: Transaction Atomicity.
        User orders Item A (Available) and Item B (Out of Stock).
        Expected result: System fails and rolls back changes to Item A.
        </summary>
        """
        # Arrange
        db, logger, config = mock_deps
        repo = OrdersRepository(db, logger, config)

        goods_a = models.Goods(id="g1", name="A", quantity_in_stock=10, price=100)
        goods_b = models.Goods(id="g2", name="B", quantity_in_stock=0, price=100)

        db.query.return_value.filter.return_value.first.side_effect = [goods_a, goods_b]

        dto = schemas.OrderCreateDTO(
            customer_name="Tester",
            items=[
                schemas.OrderItemCreateDTO(goods_id="g1", quantity=1),
                schemas.OrderItemCreateDTO(goods_id="g2", quantity=1)
            ]
        )

        # Act & Assert
        with pytest.raises(ValueError, match="Not enough stock"):
            repo.create_order(dto)

        # Assert
        db.rollback.assert_called_once()
        
    def test_DeleteAllOrders_WithActiveOrders_RestocksAllItems(self, mock_deps):
        """
        <summary>
        Complex: Mass Deletion Logic.
        Deleting ALL orders must return stock for diverse items correctly.
        Expected result: Stock restored for all items in all orders.
        </summary>
        """
        # Arrange
        db, logger, config = mock_deps
        repo = OrdersRepository(db, logger, config)

        goods_a = models.Goods(id="g1", quantity_in_stock=8)
        goods_b = models.Goods(id="g2", quantity_in_stock=15)

        order1 = models.Order(id="o1", status="Pending", items=[
            models.OrderItem(goods_id="g1", quantity=2)
        ])
        order2 = models.Order(id="o2", status="Pending", items=[
            models.OrderItem(goods_id="g2", quantity=5)
        ])

        db.query.return_value.filter.return_value.all.return_value = [order1, order2]
        
        def get_goods_side_effect(model_cls):
            mock_query = MagicMock()
            def filter_side_effect(condition):
                mock_filter = MagicMock()
                mock_filter.first.side_effect = [goods_a, goods_b] 
                return mock_filter
            mock_query.filter.side_effect = filter_side_effect
            return mock_query


        db.query.return_value.filter.return_value.first.side_effect = [goods_a, goods_b]

        # Act
        repo.delete_all_orders()

        # Assert
        assert goods_a.quantity_in_stock == 10
        assert goods_b.quantity_in_stock == 20
        assert db.query(models.Order).delete.called
    def test_UpdateOrder_AlreadyCancelled_ThrowsValueError(self, mock_deps):
        """
        <summary>
        Advanced Case: Ensuring that a 'Cancelled' order CANNOT be modified.
        Expected result: Repository raises ValueError if order is already Cancelled.
        </summary>
        """
        # Arrange
        db, logger, config = mock_deps
        repo = OrdersRepository(db, logger, config)
        
        # Order is already cancelled
        cancelled_order = models.Order(id="o1", status="Cancelled")
        
        # Act & Assert
        with pytest.raises(ValueError, match="is Cancelled and cannot be modified"):
            repo.update_order(cancelled_order, schemas.OrderUpdateDTO(status="Shipped"))
