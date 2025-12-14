from pydantic import BaseModel, Field, UUID4
from typing import List, Optional, Literal
from datetime import datetime
import uuid

OrderStatus = Literal["Pending", "Paid", "Shipped", "Completed", "Cancelled"]

class GoodsCreateDTO(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    price: float = Field(..., gt=0) 
    quantity_in_stock: int = Field(..., ge=0) 

class GoodsUpdateDTO(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    price: Optional[float] = Field(None, gt=0)
    quantity_in_stock: Optional[int] = Field(None, ge=0)

class GoodsDTO(BaseModel):
    id: str
    name: str
    description: Optional[str]
    price: float
    quantity_in_stock: int

    class Config:
        from_attributes = True 


class OrderItemCreateDTO(BaseModel):
    goods_id: str = Field(..., description="UUID of the goods item")
    quantity: int = Field(..., gt=0, description="Must be at least 1")

class OrderItemDTO(BaseModel):
    goods_id: str
    quantity: int

    class Config:
        from_attributes = True


class OrderCreateDTO(BaseModel):
    customer_name: str = Field(..., min_length=1, max_length=100)
    items: List[OrderItemCreateDTO] = Field(..., min_length=1)

class OrderUpdateDTO(BaseModel):
    status: OrderStatus 

class OrderDTO(BaseModel):
    id: str
    customer_name: str
    created_at: datetime
    status: OrderStatus
    items: List[OrderItemDTO]

    class Config:
        from_attributes = True