# main.py
from fastapi import FastAPI, HTTPException, Body, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import (
    create_engine, Column, Integer, String, Float, Date, ForeignKey, Enum,
    func, select, update, delete
)
from sqlalchemy.orm import sessionmaker, relationship, declarative_base, joinedload
from pydantic import BaseModel
from datetime import date
from typing import List, Optional, Dict
import enum

# ----------------------------------------------------------------------
# SQLAlchemy setup
# ----------------------------------------------------------------------
Base = declarative_base()

class StockStatus(enum.Enum):
    in_stock = "in_stock"
    sold = "sold"
    defective = "defective"
    returned = "returned"

class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    description = Column(String)
    products = relationship("Product", back_populates="category")

class Customer(Base):
    __tablename__ = "customers"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    phone = Column(String, nullable=True)
    orders = relationship("Order", back_populates="customer")

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"))
    brand = Column(String, nullable=False)
    model_name = Column(String, nullable=False)
    price = Column(Float, nullable=False)
    sku = Column(String, unique=True)
    category = relationship("Category", back_populates="products")
    stock_items = relationship("StockItem", back_populates="product")
    order_items = relationship("OrderItem", back_populates="product")

class StockItem(Base):
    __tablename__ = "stock_items"
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"))
    serial_number = Column(String, unique=True, nullable=False)
    purchase_date = Column(Date, default=date.today)
    warranty_expiry = Column(Date, nullable=True)
    status = Column(Enum(StockStatus), default=StockStatus.in_stock)
    sold_to_customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True)

    product = relationship("Product", back_populates="stock_items")
    sold_to = relationship("Customer")
    order = relationship("Order", back_populates="stock_items")

class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    order_date = Column(Date, default=date.today)
    total_amount = Column(Float, default=0.0)
    status = Column(String, default="Pending")

    customer = relationship("Customer", back_populates="orders")
    order_items = relationship("OrderItem", back_populates="order")
    stock_items = relationship("StockItem", back_populates="order")

class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    quantity = Column(Integer, nullable=False)
    price_each = Column(Float, nullable=False)
    stock_item_id = Column(Integer, ForeignKey("stock_items.id"), nullable=True)

    order = relationship("Order", back_populates="order_items")
    product = relationship("Product", back_populates="order_items")

# ----------------------------------------------------------------------
# DB connection
# ----------------------------------------------------------------------
engine = create_engine("sqlite:///shop.db", echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
Base.metadata.create_all(bind=engine)

# ----------------------------------------------------------------------
# FastAPI app
# ----------------------------------------------------------------------
app = FastAPI(title="Mini Shop API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------------------------------------------------------------
# Pydantic schemas
# ----------------------------------------------------------------------
class CategorySchema(BaseModel):
    name: str
    description: Optional[str] = None
    class Config: from_attributes = True

class CustomerSchema(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    class Config: from_attributes = True

class ProductSchema(BaseModel):
    category_id: int
    brand: str
    model_name: str
    price: float
    sku: Optional[str] = None
    class Config: from_attributes = True

class StockItemSchema(BaseModel):
    product_id: int
    serial_number: str
    purchase_date: Optional[date] = None
    warranty_expiry: Optional[date] = None
    class Config: from_attributes = True

class BatchStockIn(BaseModel):
    items: List[StockItemSchema]

class OrderItemIn(BaseModel):
    product_id: int
    quantity: int

class OrderCreate(BaseModel):
    customer_id: int
    items: List[OrderItemIn]

class OrderPatch(BaseModel):
    status: Optional[str] = None

# ----------------------------------------------------------------------
# Dependency
# ----------------------------------------------------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ----------------------------------------------------------------------
# CATEGORIES
# ----------------------------------------------------------------------
@app.get("/categories", response_model=List[CategorySchema])
def list_categories(db=Depends(get_db)):
    return db.query(Category).all()

@app.post("/categories", response_model=CategorySchema)
def create_category(cat: CategorySchema, db=Depends(get_db)):
    new_cat = Category(**cat.model_dump())
    db.add(new_cat)
    db.commit()
    db.refresh(new_cat)
    return new_cat

# ----------------------------------------------------------------------
# CUSTOMERS
# ----------------------------------------------------------------------
@app.get("/customers", response_model=List[CustomerSchema])
def list_customers(db=Depends(get_db)):
    return db.query(Customer).all()

@app.post("/customers", response_model=CustomerSchema)
def create_customer(cust: CustomerSchema, db=Depends(get_db)):
    new_cust = Customer(**cust.model_dump())
    db.add(new_cust)
    db.commit()
    db.refresh(new_cust)
    return new_cust

@app.put("/customers/{customer_id}", response_model=CustomerSchema)
def update_customer(customer_id: int, cust: CustomerSchema, db=Depends(get_db)):
    db_cust = db.get(Customer, customer_id)
    if not db_cust:
        raise HTTPException(404, "Customer not found")
    for k, v in cust.model_dump().items():
        setattr(db_cust, k, v)
    db.commit()
    db.refresh(db_cust)
    return db_cust

# ----------------------------------------------------------------------
# PRODUCTS
# ----------------------------------------------------------------------
@app.get("/products", response_model=List[ProductSchema])
def list_products(db=Depends(get_db)):
    return db.query(Product).all()

@app.post("/products", response_model=ProductSchema)
def create_product(prod: ProductSchema, db=Depends(get_db)):
    new_prod = Product(**prod.model_dump())
    db.add(new_prod)
    db.commit()
    db.refresh(new_prod)
    return new_prod

@app.put("/products/{product_id}", response_model=ProductSchema)
def update_product(product_id: int, prod: ProductSchema, db=Depends(get_db)):
    db_prod = db.get(Product, product_id)
    if not db_prod:
        raise HTTPException(404, "Product not found")
    for k, v in prod.model_dump().items():
        setattr(db_prod, k, v)
    db.commit()
    db.refresh(db_prod)
    return db_prod

@app.delete("/products/{product_id}")
def delete_product(product_id: int, db=Depends(get_db)):
    prod = db.get(Product, product_id)
    if not prod:
        raise HTTPException(404, "Product not found")
    # delete associated stock
    db.query(StockItem).filter(StockItem.product_id == product_id).delete()
    db.delete(prod)
    db.commit()
    return {"detail": "Product and its stock deleted"}

# ----------------------------------------------------------------------
# STOCK
# ----------------------------------------------------------------------
@app.get("/stock", response_model=List[StockItemSchema])
def list_stock(db=Depends(get_db)):
    return db.query(StockItem).all()

@app.post("/stock", response_model=StockItemSchema)
def add_stock(item: StockItemSchema, db=Depends(get_db)):
    new_item = StockItem(**item.model_dump())
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    return new_item

@app.post("/stock/batch", response_model=List[StockItemSchema])
def add_stock_batch(payload: BatchStockIn, db=Depends(get_db)):
    added = []
    for it in payload.items:
        if db.query(StockItem).filter(StockItem.serial_number == it.serial_number).first():
            raise HTTPException(400, f"Serial {it.serial_number} already exists")
        ns = StockItem(**it.model_dump())
        db.add(ns)
        added.append(ns)
    db.commit()
    for a in added:
        db.refresh(a)
    return added

# ----------------------------------------------------------------------
# ORDERS
# ----------------------------------------------------------------------
@app.get("/orders")
def list_orders(db=Depends(get_db)):
    return (
        db.query(Order)
        .options(
            joinedload(Order.customer),
            joinedload(Order.order_items).joinedload(OrderItem.product)
        )
        .all()
    )

@app.post("/orders")
def create_order(order_in: OrderCreate, db=Depends(get_db)):
    # verify customer
    cust = db.get(Customer, order_in.customer_id)
    if not cust:
        raise HTTPException(404, "Customer not found")

    total = 0.0
    order_items = []
    stock_updates = []

    for it in order_in.items:
        prod = db.get(Product, it.product_id)
        if not prod:
            raise HTTPException(404, f"Product {it.product_id} not found")

        # pick available stock
        avail = (
            db.query(StockItem)
            .filter(
                StockItem.product_id == it.product_id,
                StockItem.status == StockStatus.in_stock
            )
            .limit(it.quantity)
            .all()
        )
        if len(avail) < it.quantity:
            raise HTTPException(
                400,
                f"Not enough stock for {prod.brand} {prod.model_name} (need {it.quantity}, have {len(avail)})"
            )

        price_each = prod.price
        total += price_each * it.quantity

        # create OrderItem
        oi = OrderItem(
            product_id=it.product_id,
            quantity=it.quantity,
            price_each=price_each
        )
        order_items.append(oi)

        # link stock
        for stock in avail:
            stock.status = StockStatus.sold
            stock.sold_to_customer_id = order_in.customer_id
            oi.stock_item_id = stock.id   # optional traceability
            stock_updates.append(stock)

    new_order = Order(
        customer_id=order_in.customer_id,
        total_amount=total,
        order_items=order_items
    )
    db.add(new_order)
    db.commit()
    db.refresh(new_order)
    return new_order

@app.patch("/orders/{order_id}")
def patch_order(order_id: int, data: OrderPatch, db=Depends(get_db)):
    ord = db.get(Order, order_id)
    if not ord:
        raise HTTPException(404, "Order not found")
    if data.status is not None:
        ord.status = data.status
    db.commit()
    db.refresh(ord)
    return ord

# ----------------------------------------------------------------------
# Root (health-check)
# ----------------------------------------------------------------------
@app.get("/")
def root():
    return {"message": "Mini Shop API – ready!"}