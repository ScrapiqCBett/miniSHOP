from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session

# --- Operations ---
from shop_operations import (
    add_product, update_price, add_stock, create_order, view_stock,
    get_db
)

# --- Models ---
from models import Customer, Product, StockItem, Order

# =============================================================================
# FASTAPI APP
# =============================================================================
app = FastAPI(
    title="Mini Shop API",
    description="A lightweight shop management system for Kenyan retailers.",
    version="1.0.2",
    contact={"name": "ShopManager Kenya", "email": "support@shopmanager.co.ke"},
    openapi_tags=[
        {"name": "Root", "description": "General info"},
        {"name": "Products", "description": "Manage products & pricing"},
        {"name": "Stock", "description": "Track inventory"},
        {"name": "Orders", "description": "Create & view orders"},
        {"name": "Customers", "description": "Customer CRUD"},
    ],
)

# CORS — Allow frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8001", "http://localhost:8001", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =============================================================================
# PYDANTIC MODELS
# =============================================================================
class ProductOut(BaseModel):
    id: int
    category_id: int
    brand: str
    model_name: str
    price: float
    sku: Optional[str] = None

    class Config:
        from_attributes = True

class ProductIn(BaseModel):
    category_id: int
    brand: str
    model_name: str
    price: float
    sku: Optional[str] = None

class StockItemOut(BaseModel):
    id: int
    product_id: int
    serial_number: str
    status: str
    sold_to_customer_id: Optional[int] = None

    class Config:
        from_attributes = True

class AddStockIn(BaseModel):
    product_id: int
    quantity: int

class StockResponse(BaseModel):
    product_id: int
    stock: List[StockItemOut]

class OrderItemIn(BaseModel):
    product_id: int
    quantity: int

class OrderItemOut(BaseModel):
    product_id: int
    brand: str
    model: str
    quantity: int
    price_per_unit: float

class OrderIn(BaseModel):
    customer_id: int
    items: List[OrderItemIn]

class OrderOut(BaseModel):
    id: int
    customer_id: int
    total_amount: float
    status: str
    order_date: datetime
    items: Optional[List[OrderItemOut]] = None

    class Config:
        from_attributes = True

class CustomerOut(BaseModel):
    id: int
    name: str
    email: str
    phone: Optional[str] = None

    class Config:
        from_attributes = True

class CustomerIn(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None

# =============================================================================
# ROOT & HEALTH
# =============================================================================
@app.get("/", tags=["Root"])
def root():
    return {
        "message": "ShopManager API is running!",
        "time": datetime.now().strftime("%Y-%m-%d %I:%M %p EAT"),
        "docs": "/docs",
        "status": "Kenya Retail Ready"
    }

@app.get("/health", tags=["Root"])
def health_check():
    return {"status": "healthy", "timezone": "EAT"}

# =============================================================================
# PRODUCTS
# =============================================================================
@app.post("/products/", response_model=ProductOut, tags=["Products"])
def api_add_product(product: ProductIn, db: Session = Depends(get_db)):
    if product.price <= 0:
        raise HTTPException(400, "Price must be greater than 0")
    return add_product(db, product.category_id, product.brand, product.model_name, product.price, product.sku)

@app.put("/products/{product_id}", response_model=ProductOut, tags=["Products"])
def api_update_product(product_id: int, product: ProductIn, db: Session = Depends(get_db)):
    prod = db.query(Product).filter(Product.id == product_id).first()
    if not prod:
        raise HTTPException(404, "Product not found")
    for attr in ['category_id', 'brand', 'model_name', 'price', 'sku']:
        setattr(prod, attr, getattr(product, attr))
    db.commit()
    db.refresh(prod)
    return prod

@app.put("/products/{product_id}/price", response_model=ProductOut, tags=["Products"])
def api_update_price(product_id: int, new_price: float, db: Session = Depends(get_db)):
    if new_price <= 0:
        raise HTTPException(400, "New price must be greater than 0")
    try:
        return update_price(db, product_id, new_price)
    except ValueError as e:
        raise HTTPException(404, str(e))

@app.get("/products", response_model=List[ProductOut], tags=["Products"])
def list_products(db: Session = Depends(get_db)):
    return db.query(Product).order_by(Product.id).all()

@app.get("/products/{product_id}", response_model=ProductOut, tags=["Products"])
def get_product(product_id: int, db: Session = Depends(get_db)):
    prod = db.query(Product).filter(Product.id == product_id).first()
    if not prod:
        raise HTTPException(404, "Product not found")
    return prod

# =============================================================================
# STOCK
# =============================================================================
@app.post("/stock/", response_model=List[str], tags=["Stock"])
def api_add_stock(data: AddStockIn, db: Session = Depends(get_db)):
    if data.quantity <= 0:
        raise HTTPException(400, "Quantity must be positive")
    items = add_stock(db, data.product_id, data.quantity)
    return [i.serial_number for i in items]

@app.get("/stock/{product_id}", response_model=StockResponse, tags=["Stock"])
def api_view_stock(product_id: int, db: Session = Depends(get_db)):
    stock_data = view_stock(db, product_id)
    return StockResponse(
        product_id=stock_data["product_id"],
        stock=[StockItemOut(**item) for item in stock_data["stock"]]
    )

@app.get("/stock", response_model=List[StockItemOut], tags=["Stock"])
def list_all_stock(db: Session = Depends(get_db)):
    return db.query(StockItem).order_by(StockItem.id).all()

# =============================================================================
# ORDERS
# =============================================================================
@app.post("/orders/", response_model=OrderOut, tags=["Orders"])
def api_create_order(order: OrderIn, db: Session = Depends(get_db)):
    if not order.items:
        raise HTTPException(400, "Order must have at least one item")
    formatted_items = [(i.product_id, i.quantity) for i in order.items]
    try:
        order_dict = create_order(db, order.customer_id, formatted_items)
        order_dict['items'] = [OrderItemOut(**i) for i in order_dict.get('items', [])]
        return order_dict
    except ValueError as e:
        raise HTTPException(400, str(e))

@app.get("/orders", response_model=List[OrderOut], tags=["Orders"])
def list_orders(db: Session = Depends(get_db)):
    orders = db.query(Order).order_by(Order.order_date.desc()).all()
    result = []
    for order in orders:
        result.append(OrderOut(
            id=order.id,
            customer_id=order.customer_id,
            total_amount=order.total_amount,
            status=order.status,
            order_date=order.order_date,
            items=[
                OrderItemOut(
                    product_id=item.product_id,
                    brand=item.product.brand,
                    model=item.product.model_name,
                    quantity=item.quantity,
                    price_per_unit=item.price_each
                ) for item in order.order_items
            ]
        ))
    return result

@app.get("/orders/{order_id}", response_model=OrderOut, tags=["Orders"])
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(404, "Order not found")
    return OrderOut(
        id=order.id,
        customer_id=order.customer_id,
        total_amount=order.total_amount,
        status=order.status,
        order_date=order.order_date,
        items=[
            OrderItemOut(
                product_id=item.product_id,
                brand=item.product.brand,
                model=item.product.model_name,
                quantity=item.quantity,
                price_per_unit=item.price_each
            ) for item in order.order_items
        ]
    )

# =============================================================================
# CUSTOMERS
# =============================================================================
@app.post("/customers", response_model=CustomerOut, tags=["Customers"])
def api_add_customer(customer: CustomerIn, db: Session = Depends(get_db)):
    db_customer = Customer(**customer.dict())
    db.add(db_customer)
    db.commit()
    db.refresh(db_customer)
    return db_customer

@app.get("/customers", response_model=List[CustomerOut], tags=["Customers"])
def list_customers(db: Session = Depends(get_db)):
    return db.query(Customer).order_by(Customer.id).all()

@app.get("/customers/{customer_id}", response_model=CustomerOut, tags=["Customers"])
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    cust = db.query(Customer).filter(Customer.id == customer_id).first()
    if not cust:
        raise HTTPException(404, "Customer not found")
    return cust

@app.put("/customers/{customer_id}", response_model=CustomerOut, tags=["Customers"])
def api_update_customer(customer_id: int, customer: CustomerIn, db: Session = Depends(get_db)):
    cust = db.query(Customer).filter(Customer.id == customer_id).first()
    if not cust:
        raise HTTPException(404, "Customer not found")
    for attr in ['name', 'email', 'phone']:
        setattr(cust, attr, getattr(customer, attr))
    db.commit()
    db.refresh(cust)
    return cust

@app.delete("/customers/{customer_id}", tags=["Customers"])
def api_delete_customer(customer_id: int, db: Session = Depends(get_db)):
    cust = db.query(Customer).filter(Customer.id == customer_id).first()
    if not cust:
        raise HTTPException(404, "Customer not found")
    db.delete(cust)
    db.commit()
    return {"detail": "Customer deleted", "id": customer_id}
