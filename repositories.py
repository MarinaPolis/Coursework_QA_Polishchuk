from sqlalchemy.orm import Session, joinedload
import models
import schemas
import logging

class GoodsRepository:
    def __init__(self, db_session: Session, logger: logging.Logger, config: dict):
        self.db = db_session
        self.logger = logger
        self.config = config

    def list_goods(self):
        self.logger.info("Fetching all goods from database")
        return self.db.query(models.Goods).all()

    def get_goods(self, goods_id: str):
        self.logger.info(f"Fetching goods with ID: {goods_id}")
        return self.db.query(models.Goods).filter(models.Goods.id == goods_id).first()
#мяу
    def create_goods(self, dto: schemas.GoodsCreateDTO):
        max_price = self.config.get('business_logic', {}).get('max_product_price', 10000)
        if dto.price > max_price:
            msg = f"Price {dto.price} exceeds maximum allowed limit of {max_price}"
            self.logger.warning(msg)
            raise ValueError(msg) 
        
        self.logger.info(f"Creating new goods: {dto.name}")
        new_goods = models.Goods(
            name=dto.name,
            description=dto.description,
            price=dto.price,
            quantity_in_stock=dto.quantity_in_stock
        )
        self.db.add(new_goods)
        self.db.commit()
        self.db.refresh(new_goods)
        return new_goods

    def update_goods(self, goods_to_update: models.Goods, dto: schemas.GoodsUpdateDTO):
        if dto.price is not None:
            max_price = self.config.get('business_logic', {}).get('max_product_price', 10000)
            if dto.price > max_price:
                raise ValueError(f"Price {dto.price} exceeds limit of {max_price}")

        self.logger.info(f"Updating goods ID: {goods_to_update.id}")
    
        update_data = dto.model_dump(exclude_unset=True)
        
        for key, value in update_data.items():
            setattr(goods_to_update, key, value)
            
        self.db.commit()
        self.db.refresh(goods_to_update)
        return goods_to_update

    def delete_goods(self, goods_id: str):
        self.logger.warning(f"Deleting goods ID: {goods_id}")
        goods = self.get_goods(goods_id)
        if not goods:
            self.logger.warning(f"Goods ID {goods_id} not found for deletion")
            return False
        self.db.delete(goods)
        self.db.commit()
        return True

    def delete_all_goods(self):
        self.logger.warning("Deleting ALL goods")
        self.db.query(models.Goods).delete()
        self.db.commit()
        return True


class OrdersRepository:
    def __init__(self, db_session: Session, logger: logging.Logger, config: dict):
        self.db = db_session
        self.logger = logger
        self.config = config

    def list_orders(self):
        self.logger.info("Fetching all orders")
        return self.db.query(models.Order).options(joinedload(models.Order.items)).all()

    def get_order(self, order_id: str):
        self.logger.info(f"Fetching order ID: {order_id}")
        return self.db.query(models.Order).filter(models.Order.id == order_id).first()

    def create_order(self, dto: schemas.OrderCreateDTO):
        self.logger.info(f"Attempting to create order for: {dto.customer_name}")
        try:
            goods_to_update = []
            total_order_cost = 0.0 

            max_qty = self.config.get('business_logic', {}).get('max_items_per_order', 100)
            min_val = self.config.get('business_logic', {}).get('min_order_total_value', 0)
            
            
            max_qty = self.config.get('business_logic', {}).get('max_items_per_order', 100)

            for item_dto in dto.items:
                if item_dto.quantity > max_qty:
                    msg = f"Quantity {item_dto.quantity} exceeds limit of {max_qty} items per goods"
                    self.logger.error(msg)
                    raise ValueError(msg)

                g = self.db.query(models.Goods).filter(models.Goods.id == item_dto.goods_id).first()
                if not g:
                    self.logger.error(f"Goods {item_dto.goods_id} not found")
                    raise ValueError(f"Goods {item_dto.goods_id} not found")
                
                if g.quantity_in_stock < item_dto.quantity:
                    self.logger.error(f"Not enough stock for {g.name}")
                    raise ValueError(f"Not enough stock for {g.name} (ID: {g.id})")
                total_order_cost += g.price * item_dto.quantity
                goods_to_update.append((g, item_dto.quantity))
            if total_order_cost < min_val:
                msg = f"Total order value ${total_order_cost} is below minimum allowed ${min_val}"
                self.logger.warning(msg)
                raise ValueError(msg)

            new_order = models.Order(
                customer_name=dto.customer_name,
                status="Pending"
            )
            self.db.add(new_order)
            
            for g, quantity in goods_to_update:
                g.quantity_in_stock -= quantity
                order_item = models.OrderItem(
                    order=new_order,
                    goods_id=g.id,
                    quantity=quantity
                )
                self.db.add(order_item)
            
            self.db.commit()
            self.db.refresh(new_order)
            self.logger.info(f"Order created successfully: {new_order.id}")
            return new_order
        
        except ValueError as e:
            self.db.rollback()
            self.logger.error(f"Order creation failed: {str(e)}")
            raise e

    
    def update_order(self, order_to_update: models.Order, dto: schemas.OrderUpdateDTO):
        self.logger.info(f"Updating status for order {order_to_update.id} to {dto.status}")
        
        if order_to_update.status == "Cancelled":
            msg = f"Order {order_to_update.id} is Cancelled and cannot be modified."
            self.logger.warning(msg)
            raise ValueError(msg)

        if dto.status == "Cancelled":
            self.logger.warning(f"Order {order_to_update.id} is being cancelled. Returning items to stock.")
            for item in order_to_update.items:
                g = self.db.query(models.Goods).filter(models.Goods.id == item.goods_id).first()
                if g:
                    g.quantity_in_stock += item.quantity
                    self.logger.info(f"Returned {item.quantity} of {g.name} to stock.")

        if dto.status:
            order_to_update.status = dto.status

        try:
            self.db.commit()
            self.db.refresh(order_to_update)
            return order_to_update
        except ValueError as e:
            self.db.rollback()
            raise e

    def delete_order(self, order_id: str):
        self.logger.warning(f"Deleting order {order_id}")
        order = self.get_order(order_id)
        if not order:
            return False
        
        try:
            if order.status != "Cancelled":
                for item in order.items:
                    g = self.db.query(models.Goods).filter(models.Goods.id == item.goods_id).first()
                    if g:
                        g.quantity_in_stock += item.quantity
                        self.logger.info(f"Returned {item.quantity} of {g.name} to stock due to order deletion.")
            else:
                 self.logger.info(f"Order {order_id} was already Cancelled. Skipping stock return.")


            self.db.delete(order)
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            self.logger.error(f"Error deleting order: {e}")
            return False
            

    def delete_all_orders(self):
        self.logger.warning("Deleting ALL orders and returning items to stock")
        try:
            active_orders = self.db.query(models.Order).filter(models.Order.status != "Cancelled").all()

            for order in active_orders:
                for item in order.items:
                    g = self.db.query(models.Goods).filter(models.Goods.id == item.goods_id).first()
                    if g:
                        g.quantity_in_stock += item.quantity
            
            self.db.query(models.OrderItem).delete()
            self.db.query(models.Order).delete()
            
            self.db.commit()
            self.logger.info("All orders deleted and stock updated.")
            return True
            
        except Exception as e:
            self.db.rollback()
            self.logger.error(f"Error deleting all orders: {e}")
            return False