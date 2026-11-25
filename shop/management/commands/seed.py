import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone

from shop.models import Category, Supplier, Product, StockIn, Sale, SaleItem


class Command(BaseCommand):
    help = 'Add some sample data'

    def handle(self, *args, **options):
        if Product.objects.exists():
            self.stdout.write('Data already exists. Nothing added.')
            return

        # users
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', '', 'admin123')
        if not User.objects.filter(username='cashier01').exists():
            User.objects.create_user('cashier01', '', 'cashier123')

        admin = User.objects.get(username='admin')
        cashier = User.objects.get(username='cashier01')

        # categories
        cat_data = [
            ('Rice & Grains', 'Rice, lentils, flour, sugar'),
            ('Oil & Spices', 'Cooking oil, ghee, spice powders'),
            ('Dairy & Eggs', 'Milk, powder milk, butter, eggs'),
            ('Snacks & Drinks', 'Biscuits, chips, juice, soft drinks'),
            ('Personal Care', 'Soap, shampoo, toothpaste'),
            ('Household', 'Detergent, dishwash, tissue'),
            ('Vegetables', 'Onion, potato, garlic, ginger'),
        ]
        cats = {}
        for name, desc in cat_data:
            cats[name] = Category.objects.create(name=name, description=desc)

        # suppliers
        sup_data = [
            ('Rahman Rice Traders', '01711-000001', 'Babubazar, Dhaka'),
            ('City Oil Distributors', '01811-000002', 'Moulvibazar, Dhaka'),
            ('Green Valley Dairy', '01911-000003', 'Savar, Dhaka'),
            ('FreshFarm Eggs', '01611-000004', 'Gazipur'),
            ('Spice House', '01511-000005', 'Shyambazar, Dhaka'),
            ('CleanHome Supplies', '01311-000006', 'Tejgaon, Dhaka'),
        ]
        sups = []
        for name, phone, address in sup_data:
            sups.append(Supplier.objects.create(name=name, phone=phone, address=address))

        # products: name, category, buy, sell, qty, reorder, supplier index
        prod_data = [
            ('Miniket Rice 5kg', 'Rice & Grains', 345, 380, 120, 10, 0),
            ('Basmati Rice 1kg', 'Rice & Grains', 160, 185, 60, 8, 0),
            ('Red Lentil 1kg', 'Rice & Grains', 118, 135, 100, 10, 0),
            ('Sugar 1kg', 'Rice & Grains', 118, 130, 90, 20, 0),
            ('Atta 2kg', 'Rice & Grains', 110, 125, 70, 10, 0),
            ('Soybean Oil 1L', 'Oil & Spices', 158, 175, 150, 15, 1),
            ('Soybean Oil 5L', 'Oil & Spices', 790, 860, 40, 10, 1),
            ('Mustard Oil 500ml', 'Oil & Spices', 140, 160, 45, 8, 1),
            ('Turmeric Powder 200g', 'Oil & Spices', 75, 90, 60, 10, 4),
            ('Chilli Powder 200g', 'Oil & Spices', 85, 100, 55, 10, 4),
            ('Eggs (dozen)', 'Dairy & Eggs', 132, 150, 80, 6, 3),
            ('Powder Milk 500g', 'Dairy & Eggs', 385, 420, 50, 12, 2),
            ('Liquid Milk 1L', 'Dairy & Eggs', 85, 95, 70, 10, 2),
            ('Butter 200g', 'Dairy & Eggs', 230, 260, 30, 5, 2),
            ('Potato Chips 100g', 'Snacks & Drinks', 40, 50, 120, 20, 5),
            ('Biscuit Pack', 'Snacks & Drinks', 25, 30, 150, 20, 5),
            ('Mango Juice 1L', 'Snacks & Drinks', 95, 110, 60, 10, 5),
            ('Bath Soap 100g', 'Personal Care', 52, 65, 80, 15, 5),
            ('Toothpaste 150g', 'Personal Care', 120, 140, 60, 15, 5),
            ('Shampoo 180ml', 'Personal Care', 210, 240, 40, 8, 5),
            ('Detergent 1kg', 'Household', 150, 175, 50, 10, 5),
            ('Dishwash Bar', 'Household', 30, 38, 90, 15, 5),
            ('Onion 1kg', 'Vegetables', 75, 90, 100, 20, 0),
            ('Potato 1kg', 'Vegetables', 35, 45, 120, 20, 0),
        ]

        today = timezone.localdate()
        products = []
        code = 8901001
        for name, cat, buy, sell, qty, reorder, sup in prod_data:
            p = Product.objects.create(
                name=name,
                category=cats[cat],
                barcode=str(code),
                buy_price=buy,
                sell_price=sell,
                quantity=qty,
                reorder_level=reorder,
            )
            code += 1
            products.append(p)

            # first stock entry for this product
            StockIn.objects.create(
                product=p,
                supplier=sups[sup],
                quantity=qty,
                unit_cost=buy,
                date=today - timedelta(days=random.randint(30, 60)),
            )

        # sales for the last 60 days
        random.seed(1)
        num = 1
        for days_ago in range(60, -1, -1):
            day = timezone.now() - timedelta(days=days_ago)
            for i in range(random.randint(2, 6)):
                picked = random.sample(products, random.randint(1, 4))

                lines = []
                subtotal = 0
                for p in picked:
                    qty = random.randint(1, 3)
                    if p.quantity < qty:
                        continue
                    lines.append((p, qty))
                    subtotal += p.sell_price * qty

                if len(lines) == 0:
                    continue

                discount = random.choice([0, 0, 0, 5, 10, 20])
                if discount > subtotal:
                    discount = 0
                total = subtotal - discount
                payment = random.choice(['Cash', 'Cash', 'Card', 'bKash'])

                sale = Sale.objects.create(
                    invoice_no='INV-%d-%04d' % (day.year, num),
                    customer_name=random.choice(['', '', 'Karim', 'Nasrin', 'Tanvir']),
                    discount=discount,
                    total=total,
                    paid_amount=total,
                    payment=payment,
                    cashier=random.choice([admin, cashier]),
                )
                # date has auto_now_add, so change it after create
                Sale.objects.filter(id=sale.id).update(date=day - timedelta(hours=i))
                num += 1

                for p, qty in lines:
                    SaleItem.objects.create(
                        sale=sale,
                        product=p,
                        quantity=qty,
                        price=p.sell_price,
                        buy_price=p.buy_price,
                    )
                    p.quantity = p.quantity - qty
                    p.save()

        # make a few products low and one out of stock for testing
        for name, qty in [('Soybean Oil 5L', 3), ('Powder Milk 500g', 4), ('Sugar 1kg', 6), ('Bath Soap 100g', 0)]:
            Product.objects.filter(name=name).update(quantity=qty)

        self.stdout.write('Sample data added.')
        self.stdout.write('Admin login: admin / admin123')
        self.stdout.write('Cashier login: cashier01 / cashier123')
