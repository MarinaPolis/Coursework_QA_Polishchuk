import pytest
from unittest.mock import MagicMock
from datetime import datetime
from main import app, container, cache
from repositories import GoodsRepository, OrdersRepository
import models

# --- FIXTURES  ---

@pytest.fixture
def client():
    """Створює тестовий клієнт Flask та очищує кеш перед кожним тестом."""
    app.config['TESTING'] = True
    cache.clear()
    with app.test_client() as client:
        yield client

@pytest.fixture
def mock_goods_repo():
    """Створює Mock для репозиторію товарів."""
    mock = MagicMock(spec=GoodsRepository)
    return mock

@pytest.fixture
def mock_orders_repo():
    """Створює Mock для репозиторію замовлень."""
    mock = MagicMock(spec=OrdersRepository)
    return mock

# 1. GOODS TESTS

class TestGoodsEndpoints:
    
    # GET /api/goods
    def test_GetGoods_Default_ReturnsListAnd200(self, client, mock_goods_repo):
        """
        <summary>
        Verify retrieving the list of all goods.
        Expected result: Status 200 OK and a non-empty list.
        </summary>
        """
        # Arrange
        item = models.Goods(id="1", name="Apple", price=10.0, quantity_in_stock=100)
        mock_goods_repo.list_goods.return_value = [item]
        
        with container.goods_repository.override(mock_goods_repo):
            # Act
            response = client.get('/api/goods')
            
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 1
        assert data[0]['name'] == "Apple"

    # GET /api/goods/<id>
    def test_GetGoodsById_ExistingId_ReturnsItemAnd200(self, client, mock_goods_repo):
        """
        <summary>
        Verify retrieving a specific item by an existing ID.
        Expected result: Status 200 OK and correct item data.
        </summary>
        """
        # Arrange
        item = models.Goods(id="1", name="Apple", price=10.0, quantity_in_stock=100)
        mock_goods_repo.get_goods.return_value = item
        
        with container.goods_repository.override(mock_goods_repo):
            # Act
            response = client.get('/api/goods/1')
        # Assert    
        assert response.status_code == 200
        assert response.get_json()['id'] == "1"

    def test_GetGoodsById_NonExistentId_Returns404(self, client, mock_goods_repo):
        """
        <summary>
        Verify handling of a request for a non-existent item ID.
        Expected result: Status 404 Not Found.
        </summary>
        """
        # Arrange
        mock_goods_repo.get_goods.return_value = None
        
        with container.goods_repository.override(mock_goods_repo):
            # Act
            response = client.get('/api/goods/999')
        # Assert    
        assert response.status_code == 404
        assert "error" in response.get_json()

    # POST /api/goods
    def test_CreateGoods_ValidPayload_ReturnsCreatedAnd201(self, client, mock_goods_repo):
        """
        <summary>
        Verify creating a new item with valid data.
        Expected result: Status 201 Created and the created object.
        </summary>
        """
        # Arrange
        new_item = models.Goods(id="2", name="Banana", price=20.0, quantity_in_stock=50)
        mock_goods_repo.create_goods.return_value = new_item
        
        payload = {"name": "Banana", "price": 20.0, "quantity_in_stock": 50}
        
        with container.goods_repository.override(mock_goods_repo):
            # Act
            response = client.post('/api/goods', json=payload)
        # Assert  
        assert response.status_code == 201
        assert response.get_json()['name'] == "Banana"

    def test_CreateGoods_MissingName_Returns400(self, client):
        """
        <summary>
        Verify input data validation (missing mandatory 'name' field).
        Expected result: Status 400 Bad Request.
        </summary>
        """
        # Arrange
        payload = {"price": 20.0} 
        # Act
        response = client.post('/api/goods', json=payload)
        # Assert
        assert response.status_code == 400

    def test_CreateGoods_PriceExceedsLimit_Returns400(self, client, mock_goods_repo):
        """
        <summary>
        Verify handling of business logic errors (price exceeds limit).
        Expected result: Status 400 Bad Request and an error message.
        </summary>
        """
        # Arrange
        mock_goods_repo.create_goods.side_effect = ValueError("Price too high")
        payload = {"name": "Gold", "price": 100000.0, "quantity_in_stock": 1}
        
        with container.goods_repository.override(mock_goods_repo):
            # Act
            response = client.post('/api/goods', json=payload)
        # Assert   
        assert response.status_code == 400
        assert response.get_json()['error'] == "Price too high"

    # PATCH /api/goods/<id>
    def test_UpdateGoods_ValidPayload_ReturnsUpdatedAnd200(self, client, mock_goods_repo):
        """
        <summary>
        Verify successful update of item data.
        Expected result: Status 200 OK and updated data.
        </summary>
        """
        # Arrange
        existing = models.Goods(id="1", name="Old Name", price=10.0, quantity_in_stock=10)
        updated = models.Goods(id="1", name="New Name", price=10.0, quantity_in_stock=10)
        
        mock_goods_repo.get_goods.return_value = existing
        mock_goods_repo.update_goods.return_value = updated
        
        payload = {"name": "New Name"}
        
        with container.goods_repository.override(mock_goods_repo):
            # Act
            response = client.patch('/api/goods/1', json=payload)
        # Assert    
        assert response.status_code == 200
        assert response.get_json()['name'] == "New Name"

    def test_UpdateGoods_NonExistentId_Returns404(self, client, mock_goods_repo):
        """
        <summary>
        Verify attempt to update a non-existent item.
        Expected result: Status 404 Not Found.
        </summary>
        """
        # Arrange
        mock_goods_repo.get_goods.return_value = None
        
        with container.goods_repository.override(mock_goods_repo):
            # Act
            response = client.patch('/api/goods/999', json={})
        # Assert   
        assert response.status_code == 404

    def test_UpdateGoods_InvalidBusinessLogic_Returns400(self, client, mock_goods_repo):
        """
        <summary>
        Verify business logic validation during update (invalid price).
        Expected result: Status 400 Bad Request.
        </summary>
        """
        # Arrange
        existing = models.Goods(id="1", price=10.0)
        mock_goods_repo.get_goods.return_value = existing
        mock_goods_repo.update_goods.side_effect = ValueError("Invalid update")
        
        with container.goods_repository.override(mock_goods_repo):
            # Act
            response = client.patch('/api/goods/1', json={"price": 99999.0})
        # Assert  
        assert response.status_code == 400
        assert "Invalid update" in response.get_json()['error']

    # DELETE /api/goods/<id>
    def test_DeleteGoods_ExistingId_Returns204(self, client, mock_goods_repo):
        """
        <summary>
        Verify successful deletion of an item.
        Expected result: Status 204 No Content.
        </summary>
        """
        # Arrange
        mock_goods_repo.delete_goods.return_value = True
        
        with container.goods_repository.override(mock_goods_repo):
            # Act
            response = client.delete('/api/goods/1')
        # Assert   
        assert response.status_code == 204

    def test_DeleteGoods_NonExistentId_Returns404(self, client, mock_goods_repo):
        """
        <summary>
        Verify deletion of a non-existent item.
        Expected result: Status 404 Not Found.
        </summary>
        """
        # Arrange
        mock_goods_repo.delete_goods.return_value = False
        
        with container.goods_repository.override(mock_goods_repo):
            # Act
            response = client.delete('/api/goods/999')
        # Assert    
        assert response.status_code == 404


# 2. ORDERS TESTS

class TestOrdersEndpoints:

    # GET /api/orders
    def test_GetOrders_Default_ReturnsListAnd200(self, client, mock_orders_repo):
        """
        <summary>
        Verify retrieving the list of all orders.
        Expected result: Status 200 OK and a list of orders.
        </summary>
        """
        # Arrange
        order = models.Order(
            id="o1", 
            customer_name="John", 
            status="Pending", 
            created_at=datetime.now(),
            items=[]
        )
        mock_orders_repo.list_orders.return_value = [order]
        
        with container.orders_repository.override(mock_orders_repo):
            # Act
            response = client.get('/api/orders')
        # Assert    
        assert response.status_code == 200
        assert len(response.get_json()) == 1

    # POST /api/orders
    def test_CreateOrder_ValidPayload_ReturnsCreatedAnd201(self, client, mock_orders_repo):
        """
        <summary>
        Verify successful creation of an order.
        Expected result: Status 201 Created.
        </summary>
        """
        # Arrange
        new_order = models.Order(
            id="o1", 
            customer_name="Alice", 
            status="Pending", 
            created_at=datetime.now(),
            items=[]
        )
        mock_orders_repo.create_order.return_value = new_order
        
        payload = {
            "customer_name": "Alice", 
            "items": [{"goods_id": "g1", "quantity": 2}]
        }
        
        with container.orders_repository.override(mock_orders_repo):
            # Act
            response = client.post('/api/orders', json=payload)
        # Assert    
        assert response.status_code == 201

    def test_CreateOrder_EmptyItems_Returns400(self, client):
        """
        <summary>
        Verify validation when creating an order (empty list of items).
        Expected result: Status 400 Bad Request.
        </summary>
        """
        # Arrange
        payload = {"customer_name": "Alice", "items": []} # items must not be empty
        # Act
        response = client.post('/api/orders', json=payload)
        # Assert
        assert response.status_code == 400

    def test_CreateOrder_InsufficientStock_Returns400(self, client, mock_orders_repo):
        """
        <summary>
        Verify business rules during creation (insufficient stock).
        Expected result: Status 400 Bad Request and error description.
        </summary>
        """
        # Arrange
        mock_orders_repo.create_order.side_effect = ValueError("Not enough stock")
        payload = {"customer_name": "Alice", "items": [{"goods_id": "g1", "quantity": 100}]}
        
        with container.orders_repository.override(mock_orders_repo):
            # Act
            response = client.post('/api/orders', json=payload)
        # Assert    
        assert response.status_code == 400
        assert response.get_json()['error'] == "Not enough stock"

    # PATCH /api/orders/<id>
    def test_UpdateOrder_ValidStatus_ReturnsUpdatedAnd200(self, client, mock_orders_repo):
        """
        <summary>
        Verify successful update of order status.
        Expected result: Status 200 OK and updated status.
        </summary>
        """
        # Arrange
        existing = models.Order(
            id="o1", 
            customer_name="John",
            status="Pending", 
            created_at=datetime.now(), 
            items=[]
        )
        updated = models.Order(
            id="o1", 
            customer_name="John",
            status="Shipped", 
            created_at=datetime.now(), 
            items=[]
        )
        mock_orders_repo.get_order.return_value = existing
        mock_orders_repo.update_order.return_value = updated
        
        payload = {"status": "Shipped"}
        
        with container.orders_repository.override(mock_orders_repo):
            # Act
            response = client.patch('/api/orders/o1', json=payload)
        # Assert    
        assert response.status_code == 200
        assert response.get_json()['status'] == "Shipped"

    def test_UpdateOrder_CancelledOrder_Returns400(self, client, mock_orders_repo):
        """
        <summary>
        Verify prohibition of status change for a cancelled order.
        Expected result: Status 400 Bad Request.
        </summary>
        """
        # Arrange
        existing = models.Order(id="o1", status="Cancelled")
        mock_orders_repo.get_order.return_value = existing
        mock_orders_repo.update_order.side_effect = ValueError("Order is Cancelled")
        
        with container.orders_repository.override(mock_orders_repo):
            # Act
            response = client.patch('/api/orders/o1', json={"status": "Shipped"})
        # Assert    
        assert response.status_code == 400
        assert "Order is Cancelled" in response.get_json()['error']

    # DELETE /api/orders/<id>
    def test_DeleteOrder_ExistingId_Returns204(self, client, mock_orders_repo):
        """
        <summary>
        Verify successful deletion of an order.
        Expected result: Status 204 No Content.
        </summary>
        """
        # Arrange
        mock_orders_repo.delete_order.return_value = True
        
        with container.orders_repository.override(mock_orders_repo):
            # Act
            response = client.delete('/api/orders/o1')
        # Assert    
        assert response.status_code == 204

    def test_DeleteOrder_NonExistentId_Returns404(self, client, mock_orders_repo):
        """
        <summary>
        Verify deletion of a non-existent order.
        Expected result: Status 404 Not Found.
        </summary>
        """
        # Arrange
        mock_orders_repo.delete_order.return_value = False
        
        with container.orders_repository.override(mock_orders_repo):
            # Act
            response = client.delete('/api/orders/999')
        # Assert    
        assert response.status_code == 404

# --- 3. GENERAL PURPOSE TESTS ---

def test_DeleteAllGoods_Default_Returns204(client, mock_goods_repo):
    """
    <summary>
    Verify mass deletion of all goods.
    Expected result: Status 204 No Content.
    </summary>
    """
    # Arrange
    with container.goods_repository.override(mock_goods_repo):
        # Act
        response = client.delete('/api/goods')
    # Assert
    assert response.status_code == 204

def test_DeleteAllOrders_Default_Returns204(client, mock_orders_repo):
    """
    <summary>
    Verify mass deletion of all orders.
    Expected result: Status 204 No Content.
    </summary>
    """
    # Arrange
    with container.orders_repository.override(mock_orders_repo):
        # Act
        response = client.delete('/api/orders')
    # Assert
    assert response.status_code == 204