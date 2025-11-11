from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import random
import faker

from shop_operations import engine
from models import Customer, Product, StockItem, StockStatus, Category

# --- Session setup ---
session = Session(bind=engine)
fake = faker.Faker()

# === 1. Clear existing data ===
session.query(StockItem).delete()
session.query(Product).delete()
session.query(Category).delete()
session.query(Customer).delete()
session.commit()

# === 2. Insert Categories ===
categories = [
    Category(name="Laptops"),
    Category(name="Phones"),
    Category(name="Accessories"),
]
session.add_all(categories)
session.commit()
print("Categories inserted successfully.")

# === 3. Insert Products (10) ===
products = [
    Product(category_id=1, brand="Dell", model_name="XPS 13", price=1100.00, sku="LAP-DX13"),
    Product(category_id=1, brand="HP", model_name="Spectre x360", price=1200.00, sku="LAP-HPX360"),
    Product(category_id=1, brand="Lenovo", model_name="ThinkPad X1", price=1300.00, sku="LAP-LTX1"),
    Product(category_id=1, brand="Asus", model_name="ZenBook 14", price=1050.00, sku="LAP-ASZ14"),
    Product(category_id=2, brand="Apple", model_name="iPhone 14", price=999.00, sku="PHN-IP14"),
    Product(category_id=2, brand="Samsung", model_name="Galaxy S23", price=950.00, sku="PHN-S23"),
    Product(category_id=2, brand="Google", model_name="Pixel 8", price=899.00, sku="PHN-PX8"),
    Product(category_id=2, brand="OnePlus", model_name="10 Pro", price=799.00, sku="PHN-OP10P"),
    Product(category_id=3, brand="Logitech", model_name="MX Master 3", price=99.00, sku="ACC-LMX3"),
    Product(category_id=3, brand="Sony", model_name="WH-1000XM5", price=350.00, sku="ACC-SXM5"),
]
session.add_all(products)
session.commit()
print("Products inserted successfully.")

# === 4. Insert 50 Customers ===
customers = []
for _ in range(50):
    name = fake.name()
    email = fake.unique.email()
    phone = fake.phone_number()
    customers.append(Customer(name=name, email=email, phone=phone))

session.add_all(customers)
session.commit()
print("50 customers inserted successfully.")

# === 5. Insert Stock Items ===
for product in session.query(Product).all():
    for i in range(random.randint(5, 12)):  # 5–12 units per product
        stock = StockItem(
            product_id=product.id,
            serial_number=f"SN-{product.id}-{i+1:03}",
            purchase_date=datetime.now() - timedelta(days=random.randint(10, 120)),
            warranty_expiry=datetime.now() + timedelta(days=365),
            status=StockStatus.in_stock
        )
        session.add(stock)

session.commit()
print("Stock items inserted successfully.")

print("\nAll demo data successfully added! ✅")
