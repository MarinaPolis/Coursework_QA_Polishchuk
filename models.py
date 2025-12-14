import uuid
from sqlalchemy import Column, String, Float, Integer, ForeignKey, DateTime, func, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID  # Використовуємо UUID, але для SQLite він буде як String
from database import Base

def generate_uuid():
    return str(uuid.uuid4())

class Goods(Base):
    __tablename__ = "goods"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, nullable=False, index=True)
    description = Column(String, nullable=True)
    price = Column(Float, nullable=False)
    quantity_in_stock = Column(Integer, nullable=False)

class Order(Base):
    __tablename__ = "orders"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    customer_name = Column(String, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    status = Column(Enum("Pending", "Paid", "Shipped", "Completed", "Cancelled", name="order_status_enum"), nullable=False, default="Pending")
    
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")

class OrderItem(Base):
    __tablename__ = "order_items"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    order_id = Column(String, ForeignKey("orders.id"), nullable=False)
    goods_id = Column(String, ForeignKey("goods.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    
    order = relationship("Order", back_populates="items")
    goods = relationship("Goods")