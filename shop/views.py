from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages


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
def products(request):
    if not request.user.is_staff:
        return redirect('new_sale')
    return render(request, 'shop/coming_soon.html', {'title': 'Products'})


@login_required
def stock_in(request):
    if not request.user.is_staff:
        return redirect('new_sale')
    return render(request, 'shop/coming_soon.html', {'title': 'Stock In'})


@login_required
def suppliers(request):
    if not request.user.is_staff:
        return redirect('new_sale')
    return render(request, 'shop/coming_soon.html', {'title': 'Suppliers'})


@login_required
def categories(request):
    if not request.user.is_staff:
        return redirect('new_sale')
    return render(request, 'shop/coming_soon.html', {'title': 'Categories'})


@login_required
def reports(request):
    if not request.user.is_staff:
        return redirect('new_sale')
    return render(request, 'shop/coming_soon.html', {'title': 'Reports'})
