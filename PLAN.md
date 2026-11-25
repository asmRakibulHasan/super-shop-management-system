# Super Shop Management System - Plan

Stack: Django 4.2 (works on Python 3.9), SQLite, plain HTML templates, one `style.css`.
No JavaScript except `window.print()` for printing.

## Pages (from the design)

1. Login
2. Dashboard - today's sales, profit, items sold, low stock list, top 5 products, last 5 invoices, 7 day bar chart
3. Products - list with search, category filter, low/out of stock filter, edit, delete
4. Add / Edit Product form
5. Categories - add, list, rename
6. Suppliers - add, list, edit
7. Stock In - choose supplier, product, quantity, cost. Stock goes up
8. New Sale - product grid, cart, discount, payment (Cash / Card / bKash). Stock goes down
9. Invoice - printable receipt
10. Sales History - search, date filter, payment filter
11. Reports - daily / monthly revenue, cost, profit, sales by category

Roles:
- Admin - can see everything
- Cashier - can see only New Sale and Sales

## Folder structure

```
supershop/            settings, urls
shop/
  models.py
  views.py            simple function views
  urls.py
  admin.py
  templates/shop/     base.html + one html file per page
  static/shop/style.css
manage.py
```

## Models

- **Category**: name, description
- **Supplier**: name, phone, address
- **Product**: name, category (FK), barcode, buy_price, sell_price, quantity, reorder_level
- **StockIn**: product (FK), supplier (FK), quantity, unit_cost, date
- **Sale**: invoice_no, customer_name, phone, discount, total, paid_amount, payment, cashier (FK User), date
- **SaleItem**: sale (FK), product (FK), quantity, price, buy_price

## Login and roles

- Use Django's built-in `User` and login view.
- Superuser or `is_staff` user = Admin. Any other user = Cashier.
- Pages use `@login_required`.
- Admin pages check `if not request.user.is_staff: return redirect(...)`.

## How each part works

- **Forms**: plain `<form method="post">`. Views read `request.POST` directly.
- **Cart**: stored in `request.session`. The "Add", "+" and "-" buttons are small POST forms, so no JS is needed.
- **New Sale form**: customer name, phone, discount, payment type and a "Paid amount" box.
- **Complete sale**: create a `Sale` and its `SaleItem` rows, reduce each product's quantity, then redirect to the invoice page.
- **Stock In save**: create a `StockIn` row and increase the product's quantity.
- **Dashboard / Reports**: simple loops and `Sum` queries. Bars are a div with `style="width:{{ x }}%"`.
- **Profit**: `(price - buy_price) * quantity` from `SaleItem`.
- **Delete category**: not allowed while it still has products. Show a message instead.
- **Invoice**: same as the design. Shows items, subtotal, discount, total, paid amount and change (`paid_amount - total`). Also shows "Stock updated" lines (old qty -> new qty). Print button uses `window.print()`.

## Style

- One `style.css` using the design colours:
  - Ink `#1C1C1A`, Ground `#F5F4EF`, Card `#FFFFFF`
  - Yellow `#F2B705` for buttons
  - In stock `#1E6B3C` on `#E3F3E8`
  - Low / out `#B42318` on `#FDECEA`
- Dark top nav in `base.html`. Every page extends it.
- Simple class names: `.btn`, `.card`, `.table`, `.badge`.
- No inline styles.

## Keep it simple (student style)

- Only short, plain comments, like `# reduce stock`
- No class-based views, no Django form classes, no extra layers
- Some repeated code is fine
- Plain variable names: `total`, `items`, `p`

## Order of work

1. Create a venv, install Django 4.2, start the project and app
2. Models, migrations, register them in admin
3. `base.html` with the nav, plus `style.css`
4. Login / logout
5. Categories, then Suppliers, then Products (add, edit, delete, list)
6. Stock In
7. New Sale (session cart), then Invoice
8. Sales History
9. Dashboard
10. Reports
11. Sample data script and `README.txt` with run steps

## Simplified from the design

- New Sale search reloads the page (GET form). No live filtering.
- Pagination uses Django `Paginator` with Prev, page numbers and Next, like the design.

## Run steps (after build)

```
python3 -m venv venv
source venv/bin/activate
pip install "django>=4.2,<5"
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
