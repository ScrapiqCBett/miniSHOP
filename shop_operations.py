# shop_operations.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
from models import Base, Customer, Product, StockItem, Order, OrderItem
from datetime import datetime, timedelta
from typing import List, Tuple, Optional

# ========================================
# DATABASE SETUP
# ========================================
SQLALCHEMY_DATABASE_URL = "sqlite:///./shop.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

# Dependency for FastAPI
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ========================================
# PRODUCTS
# ========================================
def add_product(
    db: Session,
    category_id: int,
    brand: str,
    model_name: str,
    price: float,
    sku: Optional[str] = None
):
    product = Product(
        category_id=category_id,
        brand=brand,
        model_name=model_name,
        price=price,
        sku=sku
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product

def update_price(db: Session, product_id: int, new_price: float):
    product = db.get(Product, product_id)
    if not product:
        raise ValueError("Product not found")
    product.price = new_price
    db.commit()
    db.refresh(product)
    return product

# ========================================
# STOCK
# ========================================
def add_stock(db: Session, product_id: int, quantity: int, warranty_days: int = 365) -> List[StockItem]:
    product = db.get(Product, product_id)
    if not product:
        raise ValueError("Product not found")

    count = db.query(StockItem).filter_by(product_id=product_id).count()

    items = []
    for i in range(quantity):
        serial = f"{product.brand[:3].upper()}-{product_id:03d}-{count + i + 1:04d}"
        stock_item = StockItem(
            product_id=product_id,
            serial_number=serial,
            purchase_date=datetime.utcnow(),
            warranty_expiry=datetime.utcnow() + timedelta(days=warranty_days),
            status="in_stock"
        )
        db.add(stock_item)
        items.append(stock_item)
    db.commit()
    return items

def view_stock(db: Session, product_id: int):
    stock = db.query(StockItem).filter_by(product_id=product_id).all()
    available_count = db.query(StockItem).filter_by(product_id=product_id, status='in_stock').count()
    # return a list of dicts instead of string
    items_list = [
        {
            "id": s.id,
            "product_id": s.product_id,
            "serial_number": s.serial_number,
            "status": s.status,
            "sold_to_customer_id": s.sold_to_customer_id
        } for s in stock
    ]
    return {
        "product_id": product_id,
        "stock": items_list,
        "available_stock": available_count
    }

# ========================================
# ORDERS
# ========================================
def create_order(db: Session, customer_id: int, items: List[Tuple[int, int]]):
    """
    Create an order
    items = [(product_id, quantity), ...]
    Uses a transaction to ensure all-or-nothing.
    Returns a dict compatible with OrderOut.
    """
    try:
        customer = db.get(Customer, customer_id)
        if not customer:
            raise ValueError("Customer not found")

        order = Order(
            customer_id=customer_id,
            order_date=datetime.utcnow(),
            total_amount=0,
            status="pending"
        )
        db.add(order)
        db.flush()  # flush to get order.id

        total = 0
        order_items_list = []

        for product_id, qty in items:
            product = db.get(Product, product_id)
            if not product:
                raise ValueError(f"Product {product_id} not found")

            available = db.query(StockItem).filter(
                StockItem.product_id == product_id,
                StockItem.status == "in_stock"
            ).limit(qty).all()

            if len(available) < qty:
                raise ValueError(f"Not enough stock for {product.brand} {product.model_name}")

            for stock_item in available:
                stock_item.status = "sold"
                stock_item.sold_to_customer_id = customer_id
                stock_item.order_id = order.id

                order_item = OrderItem(
                    order_id=order.id,
                    product_id=product_id,
                    quantity=1,
                    price_each=product.price,
                    stock_item_id=stock_item.id
                )
                db.add(order_item)
                total += product.price

            order_items_list.append({
                "product_id": product_id,
                "brand": product.brand,
                "model": product.model_name,
                "quantity": qty,
                "price_per_unit": product.price
            })

        order.total_amount = total
        order.status = "shipped"
        db.commit()
        db.refresh(order)

        return {
            "id": order.id,
            "customer_id": order.customer_id,
            "total_amount": total,
            "status": order.status,
            "order_date": order.order_date,
            "items": order_items_list
        }

    except (ValueError, SQLAlchemyError) as e:
        db.rollback()
        raise e
