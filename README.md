Mini Shop API

A lightweight shop management system built with FastAPI and SQLAlchemy.
It is designed for small retailers to manage products, stock, customers, and orders efficiently.

Features

Add, update, and list products

Track stock and manage inventory

Create and manage customer orders

Manage customer information

Automatically calculate total order amounts

Ready for deployment on Render, Railway, or any FastAPI-compatible hosting platform

Tech Stack

Backend: FastAPI

Database: SQLite (default, easily replaceable)

ORM: SQLAlchemy

Validation: Pydantic

Frontend (optional): HTML, CSS, and JavaScript

Server: Uvicorn

Folder Structure
etl_prjct/
│
├── api.py                  # Main FastAPI application
├── models.py               # SQLAlchemy models
├── shop_operations.py      # Business logic for the shop
├── check_tables.py         # Verifies database and tables
├── requirements.txt        # Project dependencies
├── README.md               # Project documentation
├── frontend/               # Optional web dashboard (HTML, CSS, JS)
└── shop.db                 # SQLite database (auto-generated)

Setup Instructions
1. Clone or Copy the Project
cd C:\etl_prjct

2. Create a Virtual Environment
python -m venv .venv

3. Activate the Environment

Windows PowerShell:

& .venv\Scripts\Activate.ps1

4. Install Dependencies
pip install -r requirements.txt

5. Run the API
uvicorn api:app --reload

6. Access in the Browser

API Docs: http://127.0.0.1:8000/docs

Health Check: http://127.0.0.1:8000/health

Deployment (Free Hosting)

You can deploy this project to a free FastAPI-compatible host such as Render or Railway.

Deploy on Render (Recommended)

Push your project to a GitHub repository

Go to https://render.com

Create a new Web Service and connect your GitHub repo

Set the Start Command:

uvicorn api:app --host 0.0.0.0 --port 10000


Click Deploy

Deploy on Railway

Push your project to GitHub

Visit https://railway.app

Import your repository and deploy using the same command as above

Developer Information

Author: Adam Scott
Location: Kenya
Contact: support@shopmanager.co.ke

Version: 1.0.1

License

This project is released under the MIT License and is free for both personal and commercial use.

Example Endpoints
Method	Endpoint	Description
GET	/	Root information
GET	/health	Health check
POST	/products/	Add a new product
GET	/products/	List all products
POST	/stock/	Add stock items
POST	/orders/	Create new order
GET	/customers/	List customers