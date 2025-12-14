import pytest
from pydantic import ValidationError
import schemas

class TestDTOValidation:
    """Testing Pydantic schemas (Data Transfer Objects)."""

    # GoodsUpdateDTO Positive Tests

    @pytest.mark.parametrize("payload", [
        {"name": "New Name", "description": "Valid Desc", "price": 100.0, "quantity_in_stock": 10}, # Full
        {"price": 50.0} # Partial
    ])
    def test_GoodsUpdateDTO_ValidPayload_CreatesModel(self, payload):
        """
        <summary>
        Method: GoodsUpdateDTO (validation)
        Scenario: Valid payload (full or partial data)
        Result: Model created successfully
        </summary>
        """
        # Arrange & Act
        dto = schemas.GoodsUpdateDTO(**payload)
        
        # Assert
        # Verify that passed fields are saved correctly
        for key, value in payload.items():
            assert getattr(dto, key) == value

    # --- GoodsUpdateDTO Negative Tests ---

    @pytest.mark.parametrize("price, quantity, expected_error", [
        (-10.0, 10, "Input should be greater than 0"),            # Invalid Price
        (100.0, -5, "Input should be greater than or equal to 0") # Invalid Quantity
    ])
    def test_GoodsUpdateDTO_InvalidNumericValues_ThrowsValidationError(self, price, quantity, expected_error):
        """
        Method: GoodsUpdateDTO (validation)
        Scenario: Numeric values are out of bounds (negative)
        Result: Throws ValidationError
        """
        # Act & Assert
        with pytest.raises(ValidationError) as exc:
            schemas.GoodsUpdateDTO(price=price, quantity_in_stock=quantity)
        assert expected_error in str(exc.value)

    @pytest.mark.parametrize("name, expected_error", [
        ("a" * 101, "String should have at most 100 characters"), # Too long
        ("", "String should have at least 1 character")           # Empty
    ])
    def test_GoodsUpdateDTO_InvalidNameLength_ThrowsValidationError(self, name, expected_error):
        """
        Method: GoodsUpdateDTO (validation)
        Scenario: Name length violates constraints
        Result: Throws ValidationError
        """
        # Act & Assert
        with pytest.raises(ValidationError) as exc:
            schemas.GoodsUpdateDTO(name=name)
        assert expected_error in str(exc.value)

    # --- OrderCreateDTO Negative Tests ---

    def test_OrderCreateDTO_EmptyItemsList_ThrowsValidationError(self):
        """
        Method: OrderCreateDTO (validation)
        Scenario: Items list is empty
        Result: Throws ValidationError
        """
        # Act & Assert
        with pytest.raises(ValidationError) as exc:
            schemas.OrderCreateDTO(customer_name="Alice", items=[])
        assert "List should have at least 1 item" in str(exc.value)

    def test_OrderItemDTO_ZeroQuantity_ThrowsValidationError(self):
        """
        Method: OrderItemDTO (validation)
        Scenario: Item quantity is zero
        Result: Throws ValidationError
        """
        # Act & Assert
        with pytest.raises(ValidationError) as exc:
            schemas.OrderItemCreateDTO(goods_id="123", quantity=0)
        assert "Input should be greater than 0" in str(exc.value)
    
    # --- Status Validation Tests ---

    def test_OrderUpdateDTO_InvalidStatusString_ThrowsValidationError(self):
        """
        Method: OrderUpdateDTO (validation)
        Scenario: Status is not in the allowed list (Enum/Literal)
        Result: Throws ValidationError
        """
        # Arrange
        invalid_status = "InProcessing"  
        # Act & Assert
        with pytest.raises(ValidationError) as exc:
            schemas.OrderUpdateDTO(status=invalid_status)
        
        assert "Input should be" in str(exc.value)

    

    def test_GoodsCreateDTO_FloatQuantity_ThrowsValidationError(self):
        """
        Method: GoodsCreateDTO (validation)
        Scenario: quantity_in_stock is a float (10.5), but must be int
        Result: Throws ValidationError
        """
        # Act & Assert
        with pytest.raises(ValidationError) as exc:
            schemas.GoodsCreateDTO(
                name="Milk", 
                price=10.0, 
                quantity_in_stock=10.5 # Неціле число
            )
        assert "Input should be a valid integer" in str(exc.value)

    def test_OrderItemDTO_FloatQuantity_ThrowsValidationError(self):
        """
        Method: OrderItemCreateDTO (validation)
        Scenario: Order quantity is a float (1.5), but must be int
        Result: Throws ValidationError
        """
        # Act & Assert
        with pytest.raises(ValidationError) as exc:
            schemas.OrderItemCreateDTO(goods_id="123", quantity=1.5) # Півтора товара
        assert "Input should be a valid integer" in str(exc.value)
    def test_GoodsUpdateDTO_FloatQuantity_ThrowsValidationError(self):
        """
        Method: GoodsUpdateDTO (validation)
        Scenario: Updating quantity_in_stock with a float (10.5)
        Result: Throws ValidationError (must be integer)
        """
        # Act & Assert
        with pytest.raises(ValidationError) as exc:
            schemas.GoodsUpdateDTO(quantity_in_stock=10.5) 
        assert "Input should be a valid integer" in str(exc.value)
    