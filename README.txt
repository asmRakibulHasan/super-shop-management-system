Super Shop Management System
============================

A simple shop management project made with Django, HTML, CSS and SQLite.

Features
--------
- Login with two roles: Admin and Cashier
- Dashboard: today's sales, profit, low stock, top products, weekly chart
- Products, Categories and Suppliers (add, edit, delete)
- Stock In: add stock from a supplier
- New Sale: cart, discount, payment, paid amount
- Invoice: printable receipt
- Sales history with search and filters
- Reports: daily / monthly revenue, cost and profit

Admin can see all pages.
Cashier can see only New Sale and Sales.
(Admin = a user with "staff status". Any other user is a cashier.)


Login credentials
-----------------
These users are made by "python manage.py seed".

    Role      Username     Password
    Admin     admin        admin123
    Cashier   cashier01    cashier123

Admin panel: http://127.0.0.1:8000/admin (use the admin user)


How to run
----------
1. Create a virtual environment and turn it on

   Mac / Linux:
       python3 -m venv venv
       source venv/bin/activate

   Windows:
       python -m venv venv
       venv\Scripts\activate

2. Install Django

       pip install -r requirements.txt

3. Create the database

       python manage.py migrate

4. Add sample data (optional)

       python manage.py seed

   This makes two users:
       admin / admin123        (Admin)
       cashier01 / cashier123  (Cashier)

   Or make your own admin user:

       python manage.py createsuperuser

5. Run the server

       python manage.py runserver

6. Open http://127.0.0.1:8000 in the browser


Add a new cashier
-----------------
Go to http://127.0.0.1:8000/admin, log in as admin, and add a new user.
Do not tick "Staff status" for a cashier.


Project files
-------------
supershop/            project settings and main urls
shop/models.py        database tables
shop/views.py         all page logic
shop/urls.py          page urls
shop/templates/shop/  html pages
shop/static/shop/     style.css
shop/management/commands/seed.py   sample data
