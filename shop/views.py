from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, F, Count
from django.utils import timezone

from .models import Category, Supplier, Product, StockIn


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
    return render(request, 'shop/coming_soon.html', {'title': 'Dashboard'})


@login_required
def new_sale(request):
    return render(request, 'shop/coming_soon.html', {'title': 'New Sale'})


@login_required
def sales(request):
    return render(request, 'shop/coming_soon.html', {'title': 'Sales'})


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
    return render(request, 'shop/coming_soon.html', {'title': 'Reports'})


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
