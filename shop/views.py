from decimal import Decimal, InvalidOperation
from datetime import timedelta
from urllib.parse import urlencode

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, F, Count, Sum
from django.utils import timezone

from .models import Category, Supplier, Product, StockIn, Sale, SaleItem


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            # if not ticked, logout when browser closes
            if not request.POST.get('remember'):
                request.session.set_expiry(0)
            return redirect('dashboard')
        else:
            messages.error(request, 'Wrong username or password.')

    return render(request, 'shop/login.html')


def logout_view(request):
    if request.method == 'POST':
        logout(request)
    return redirect('login')


@login_required
def dashboard(request):
    # cashier can not see dashboard
    if not request.user.is_staff:
        return redirect('new_sale')

    today = timezone.localdate()

    # today's numbers
    today_sales = Sale.objects.filter(date__date=today)
    sales_total = today_sales.aggregate(t=Sum('total'))['t'] or 0
    invoice_count = today_sales.count()

    today_items = SaleItem.objects.filter(sale__date__date=today)
    profit = 0
    items_sold = 0
    product_ids = []
    top = {}
    for item in today_items:
        profit += item.profit()
        items_sold += item.quantity
        if item.product_id not in product_ids:
            product_ids.append(item.product_id)

        # for top 5 products
        name = item.product.name if item.product else '(deleted)'
        if name not in top:
            top[name] = {'name': name, 'qty': 0, 'amount': 0}
        top[name]['qty'] += item.quantity
        top[name]['amount'] += item.line_total()

    margin = 0
    if sales_total > 0:
        margin = round(profit / sales_total * 100, 1)

    top_list = sorted(top.values(), key=lambda x: x['qty'], reverse=True)[:5]

    # low stock
    low_stock = Product.objects.filter(quantity__lte=F('reorder_level')).order_by('quantity')

    # sales of last 7 days for the chart
    week = []
    max_amount = 0
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        amount = Sale.objects.filter(date__date=day).aggregate(t=Sum('total'))['t'] or 0
        week.append({'day': day, 'amount': amount, 'is_today': i == 0})
        if amount > max_amount:
            max_amount = amount

    week_total = 0
    for w in week:
        week_total += w['amount']
        if max_amount > 0:
            w['height'] = int(w['amount'] / max_amount * 100)
        else:
            w['height'] = 0

    recent = Sale.objects.all().order_by('-date')[:5]

    context = {
        'today': today,
        'sales_total': sales_total,
        'invoice_count': invoice_count,
        'profit': profit,
        'margin': margin,
        'items_sold': items_sold,
        'product_count': len(product_ids),
        'low_count': low_stock.count(),
        'low_stock': low_stock[:5],
        'top_list': top_list,
        'week': week,
        'week_total': week_total,
        'recent': recent,
    }
    return render(request, 'shop/dashboard.html', context)


def next_invoice_no():
    last = Sale.objects.order_by('-id').first()
    if last:
        num = last.id + 1
    else:
        num = 1
    return 'INV-%d-%04d' % (timezone.localdate().year, num)


def get_cart_lines(cart):
    # make a list of cart lines from the session cart
    lines = []
    subtotal = 0
    count = 0
    for pid, qty in cart.items():
        p = Product.objects.filter(id=pid).first()
        if p is None:
            continue
        total = p.sell_price * qty
        lines.append({'product': p, 'qty': qty, 'total': total})
        subtotal += total
        count += qty
    return lines, subtotal, count


@login_required
def new_sale(request):
    cart = request.session.get('cart', {})
    info = request.session.get('sale_info', {})

    if request.method == 'POST':
        action = request.POST.get('action')
        pid = request.POST.get('product_id')

        if action == 'add' or action == 'plus':
            p = get_object_or_404(Product, id=pid)
            qty = cart.get(pid, 0)
            if qty + 1 > p.quantity:
                messages.error(request, 'Not enough stock for %s.' % p.name)
            else:
                cart[pid] = qty + 1

        elif action == 'minus':
            if pid in cart:
                cart[pid] = cart[pid] - 1
                if cart[pid] <= 0:
                    del cart[pid]

        elif action == 'clear':
            cart = {}
            info = {}

        elif action == 'update' or action == 'complete':
            info = {
                'customer': request.POST.get('customer', '').strip(),
                'phone': request.POST.get('phone', '').strip(),
                'discount': request.POST.get('discount', '0').strip() or '0',
                'payment': request.POST.get('payment', 'Cash'),
                'paid': request.POST.get('paid', '').strip(),
            }

        request.session['cart'] = cart
        request.session['sale_info'] = info

        if action == 'complete':
            return complete_sale(request)

        return redirect(request.get_full_path())

    # product list with search and category
    q = request.GET.get('q', '').strip()
    cat = request.GET.get('cat', '')
    items = Product.objects.all().order_by('name')
    if q:
        items = items.filter(Q(name__icontains=q) | Q(barcode__icontains=q))
    if cat:
        items = items.filter(category_id=cat)

    lines, subtotal, count = get_cart_lines(cart)

    try:
        discount = Decimal(info.get('discount', '0'))
    except InvalidOperation:
        discount = 0
    total = subtotal - discount

    context = {
        'items': items,
        'cats': Category.objects.all().order_by('name'),
        'q': q,
        'cat': cat,
        'lines': lines,
        'subtotal': subtotal,
        'count': count,
        'discount': discount,
        'total': total,
        'info': info,
        'next_no': next_invoice_no(),
    }
    return render(request, 'shop/new_sale.html', context)


def complete_sale(request):
    cart = request.session.get('cart', {})
    info = request.session.get('sale_info', {})
    lines, subtotal, count = get_cart_lines(cart)

    if len(lines) == 0:
        messages.error(request, 'Cart is empty.')
        return redirect('new_sale')

    try:
        discount = Decimal(info.get('discount', '0'))
    except InvalidOperation:
        messages.error(request, 'Discount is not a valid number.')
        return redirect('new_sale')

    if discount < 0 or discount > subtotal:
        messages.error(request, 'Discount must be between 0 and subtotal.')
        return redirect('new_sale')

    total = subtotal - discount

    # if paid is empty, take it as exact amount
    paid = info.get('paid', '')
    if paid == '':
        paid = total
    else:
        try:
            paid = Decimal(paid)
        except InvalidOperation:
            messages.error(request, 'Paid amount is not a valid number.')
            return redirect('new_sale')

    if paid < total:
        messages.error(request, 'Paid amount is less than total.')
        return redirect('new_sale')

    # check stock again before saving
    for line in lines:
        if line['qty'] > line['product'].quantity:
            messages.error(request, 'Not enough stock for %s.' % line['product'].name)
            return redirect('new_sale')

    sale = Sale.objects.create(
        invoice_no=next_invoice_no(),
        customer_name=info.get('customer', ''),
        phone=info.get('phone', ''),
        discount=discount,
        total=total,
        paid_amount=paid,
        payment=info.get('payment', 'Cash'),
        cashier=request.user,
    )

    changes = []
    for line in lines:
        p = line['product']
        SaleItem.objects.create(
            sale=sale,
            product=p,
            quantity=line['qty'],
            price=p.sell_price,
            buy_price=p.buy_price,
        )
        # reduce stock
        old_qty = p.quantity
        p.quantity = p.quantity - line['qty']
        p.save()
        changes.append([p.name, old_qty, p.quantity])

    # clear the cart
    request.session['cart'] = {}
    request.session['sale_info'] = {}
    request.session['stock_changes'] = changes

    return redirect('invoice', id=sale.id)


@login_required
def invoice(request, id):
    sale = get_object_or_404(Sale, id=id)
    items = sale.saleitem_set.all()

    # stock changes are shown only once, right after the sale
    changes = request.session.pop('stock_changes', None)

    return render(request, 'shop/invoice.html', {
        'sale': sale,
        'items': items,
        'changes': changes,
    })


@login_required
def sales(request):
    q = request.GET.get('q', '').strip()
    date_from = request.GET.get('from', '')
    date_to = request.GET.get('to', '')
    payment = request.GET.get('payment', '')

    sale_list = Sale.objects.all().order_by('-date')

    if q:
        sale_list = sale_list.filter(Q(invoice_no__icontains=q) | Q(customer_name__icontains=q) | Q(phone__icontains=q))
    if date_from:
        sale_list = sale_list.filter(date__date__gte=date_from)
    if date_to:
        sale_list = sale_list.filter(date__date__lte=date_to)
    if payment:
        sale_list = sale_list.filter(payment=payment)

    # numbers for the top boxes
    invoice_count = sale_list.count()
    total_amount = sale_list.aggregate(t=Sum('total'))['t'] or 0

    sale_list = sale_list.annotate(items=Sum('saleitem__quantity'))

    paginator = Paginator(sale_list, 10)
    page = paginator.get_page(request.GET.get('page'))

    extra = urlencode({'q': q, 'from': date_from, 'to': date_to, 'payment': payment})

    context = {
        'page': page,
        'q': q,
        'date_from': date_from,
        'date_to': date_to,
        'payment': payment,
        'extra': extra,
        'invoice_count': invoice_count,
        'total_amount': total_amount,
    }
    return render(request, 'shop/sales.html', context)


@login_required
def stock_in(request):
    if not request.user.is_staff:
        return redirect('new_sale')

    if request.method == 'POST':
        supplier_id = request.POST.get('supplier')
        product_id = request.POST.get('product')
        date = request.POST.get('date')

        try:
            qty = int(request.POST.get('quantity'))
            cost = Decimal(request.POST.get('unit_cost'))
        except (InvalidOperation, TypeError, ValueError):
            qty = 0
            cost = 0

        if not supplier_id or not product_id or not date:
            messages.error(request, 'Please fill supplier, product and date.')
        elif qty <= 0 or cost <= 0:
            messages.error(request, 'Quantity and unit cost must be more than 0.')
        else:
            product = get_object_or_404(Product, id=product_id)
            old_qty = product.quantity

            StockIn.objects.create(
                product=product,
                supplier_id=supplier_id,
                quantity=qty,
                unit_cost=cost,
                date=date,
            )

            # increase stock
            product.quantity = product.quantity + qty
            product.save()

            messages.success(request, 'Stock saved. %s: %d → %d (total cost ৳ %s)' % (product.name, old_qty, product.quantity, qty * cost))
            return redirect('stock_in')

    context = {
        'suppliers': Supplier.objects.all().order_by('name'),
        'products': Product.objects.all().order_by('name'),
        'recent': StockIn.objects.all().order_by('-date', '-id')[:10],
        'today': timezone.localdate().isoformat(),
        'sel_supplier': request.GET.get('supplier', ''),
        'sel_product': request.GET.get('product', ''),
    }
    return render(request, 'shop/stock_in.html', context)


@login_required
def reports(request):
    if not request.user.is_staff:
        return redirect('new_sale')

    view = request.GET.get('view', 'monthly')
    today = timezone.localdate()

    # default dates
    if view == 'daily':
        default_from = today.replace(day=1)
    else:
        default_from = (today.replace(day=1) - timedelta(days=150)).replace(day=1)

    date_from = request.GET.get('from') or default_from.isoformat()
    date_to = request.GET.get('to') or today.isoformat()

    sale_list = Sale.objects.filter(date__date__gte=date_from, date__date__lte=date_to).order_by('date')
    items = SaleItem.objects.filter(sale__in=sale_list)

    # group by day or month
    rows = {}
    for sale in sale_list:
        local_date = timezone.localtime(sale.date)
        if view == 'daily':
            key = local_date.strftime('%d %b %Y')
        else:
            key = local_date.strftime('%B %Y')
        if key not in rows:
            rows[key] = {'name': key, 'invoices': 0, 'revenue': 0, 'cost': 0, 'profit': 0}
        rows[key]['invoices'] += 1

    revenue = 0
    cost = 0
    cats = {}
    for item in items:
        local_date = timezone.localtime(item.sale.date)
        if view == 'daily':
            key = local_date.strftime('%d %b %Y')
        else:
            key = local_date.strftime('%B %Y')

        line_revenue = item.price * item.quantity
        line_cost = item.buy_price * item.quantity
        rows[key]['revenue'] += line_revenue
        rows[key]['cost'] += line_cost
        rows[key]['profit'] += line_revenue - line_cost
        revenue += line_revenue
        cost += line_cost

        # sales by category
        if item.product:
            cat_name = item.product.category.name
        else:
            cat_name = 'Other'
        if cat_name not in cats:
            cats[cat_name] = 0
        cats[cat_name] += line_revenue

    cat_list = []
    for name, amount in cats.items():
        percent = 0
        if revenue > 0:
            percent = int(amount / revenue * 100)
        cat_list.append({'name': name, 'amount': amount, 'percent': percent})
    cat_list = sorted(cat_list, key=lambda x: x['amount'], reverse=True)

    context = {
        'view': view,
        'date_from': date_from,
        'date_to': date_to,
        'rows': rows.values(),
        'revenue': revenue,
        'cost': cost,
        'profit': revenue - cost,
        'invoice_count': sale_list.count(),
        'cat_list': cat_list,
    }
    return render(request, 'shop/reports.html', context)


# ---------- Categories ----------

@login_required
def categories(request):
    if not request.user.is_staff:
        return redirect('new_sale')

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        if name == '':
            messages.error(request, 'Category name is required.')
        else:
            Category.objects.create(name=name, description=description)
            messages.success(request, 'Category added.')
            return redirect('categories')

    cats = Category.objects.annotate(count=Count('product')).order_by('name')
    return render(request, 'shop/categories.html', {'cats': cats})


@login_required
def edit_category(request, id):
    if not request.user.is_staff:
        return redirect('new_sale')

    cat = get_object_or_404(Category, id=id)

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        if name == '':
            messages.error(request, 'Category name is required.')
        else:
            cat.name = name
            cat.description = request.POST.get('description', '').strip()
            cat.save()
            messages.success(request, 'Category updated.')
            return redirect('categories')

    return render(request, 'shop/edit_category.html', {'cat': cat})


@login_required
def delete_category(request, id):
    if not request.user.is_staff:
        return redirect('new_sale')

    cat = get_object_or_404(Category, id=id)
    if request.method == 'POST':
        # can not delete if it has products
        if cat.product_set.count() > 0:
            messages.error(request, 'This category has products. Move its products first.')
        else:
            cat.delete()
            messages.success(request, 'Category deleted.')
    return redirect('categories')


# ---------- Suppliers ----------

@login_required
def suppliers(request):
    if not request.user.is_staff:
        return redirect('new_sale')

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()
        if name == '' or phone == '':
            messages.error(request, 'Name and phone are required.')
        else:
            Supplier.objects.create(name=name, phone=phone, address=address)
            messages.success(request, 'Supplier added.')
            return redirect('suppliers')

    supplier_list = Supplier.objects.all().order_by('name')

    # find last delivery and total bought for each supplier
    for s in supplier_list:
        entries = StockIn.objects.filter(supplier=s).order_by('-date')
        s.last = None
        s.total = 0
        if entries:
            s.last = entries[0].date
        for e in entries:
            s.total += e.quantity * e.unit_cost

        words = s.name.split()
        s.initials = ''
        for w in words[:2]:
            s.initials += w[0].upper()

    return render(request, 'shop/suppliers.html', {'suppliers': supplier_list})


@login_required
def edit_supplier(request, id):
    if not request.user.is_staff:
        return redirect('new_sale')

    s = get_object_or_404(Supplier, id=id)

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        phone = request.POST.get('phone', '').strip()
        if name == '' or phone == '':
            messages.error(request, 'Name and phone are required.')
        else:
            s.name = name
            s.phone = phone
            s.address = request.POST.get('address', '').strip()
            s.save()
            messages.success(request, 'Supplier updated.')
            return redirect('suppliers')

    return render(request, 'shop/edit_supplier.html', {'s': s})


# ---------- Products ----------

@login_required
def products(request):
    if not request.user.is_staff:
        return redirect('new_sale')

    q = request.GET.get('q', '').strip()
    cat = request.GET.get('category', '')
    stock = request.GET.get('stock', '')

    items = Product.objects.all().order_by('name')

    if q:
        items = items.filter(Q(name__icontains=q) | Q(barcode__icontains=q))
    if cat:
        items = items.filter(category_id=cat)
    if stock == 'low':
        items = items.filter(quantity__gt=0, quantity__lte=F('reorder_level'))
    elif stock == 'out':
        items = items.filter(quantity=0)

    paginator = Paginator(items, 10)
    page = paginator.get_page(request.GET.get('page'))

    # keep the filters when changing page
    extra = urlencode({'q': q, 'category': cat, 'stock': stock})

    low_count = Product.objects.filter(quantity__gt=0, quantity__lte=F('reorder_level')).count()
    out_count = Product.objects.filter(quantity=0).count()

    context = {
        'page': page,
        'cats': Category.objects.all().order_by('name'),
        'q': q,
        'cat': cat,
        'stock': stock,
        'extra': extra,
        'total_products': Product.objects.count(),
        'total_cats': Category.objects.count(),
        'low_count': low_count,
        'out_count': out_count,
    }
    return render(request, 'shop/products.html', context)


def save_product(request, p):
    # read the form and save the product. returns True if saved
    name = request.POST.get('name', '').strip()
    category_id = request.POST.get('category')
    barcode = request.POST.get('barcode', '').strip()

    try:
        buy = Decimal(request.POST.get('buy_price'))
        sell = Decimal(request.POST.get('sell_price'))
        qty = int(request.POST.get('quantity'))
        reorder = int(request.POST.get('reorder_level'))
    except (InvalidOperation, TypeError, ValueError):
        messages.error(request, 'Please enter valid numbers for price and stock.')
        return False

    if name == '' or not category_id:
        messages.error(request, 'Name and category are required.')
        return False

    if buy < 0 or sell < 0 or qty < 0 or reorder < 0:
        messages.error(request, 'Numbers can not be negative.')
        return False

    p.name = name
    p.category_id = category_id
    p.barcode = barcode
    p.buy_price = buy
    p.sell_price = sell
    p.quantity = qty
    p.reorder_level = reorder
    p.save()
    return True


@login_required
def add_product(request):
    if not request.user.is_staff:
        return redirect('new_sale')

    p = Product()
    if request.method == 'POST':
        if save_product(request, p):
            messages.success(request, 'Product added.')
            return redirect('products')

    return render(request, 'shop/product_form.html', {
        'p': p,
        'cats': Category.objects.all().order_by('name'),
        'is_edit': False,
    })


@login_required
def edit_product(request, id):
    if not request.user.is_staff:
        return redirect('new_sale')

    p = get_object_or_404(Product, id=id)
    if request.method == 'POST':
        if save_product(request, p):
            messages.success(request, 'Product updated.')
            return redirect('products')

    profit = p.sell_price - p.buy_price
    margin = 0
    if p.sell_price > 0:
        margin = round(profit / p.sell_price * 100, 1)

    return render(request, 'shop/product_form.html', {
        'p': p,
        'cats': Category.objects.all().order_by('name'),
        'is_edit': True,
        'profit': profit,
        'margin': margin,
    })


@login_required
def delete_product(request, id):
    if not request.user.is_staff:
        return redirect('new_sale')

    p = get_object_or_404(Product, id=id)
    if request.method == 'POST':
        p.delete()
        messages.success(request, 'Product deleted.')
    return redirect('products')
