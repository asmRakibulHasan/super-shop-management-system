from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    path('new-sale/', views.new_sale, name='new_sale'),
    path('sales/', views.sales, name='sales'),
    path('sales/<int:id>/', views.invoice, name='invoice'),

    path('products/', views.products, name='products'),
    path('products/add/', views.add_product, name='add_product'),
    path('products/<int:id>/edit/', views.edit_product, name='edit_product'),
    path('products/<int:id>/delete/', views.delete_product, name='delete_product'),

    path('stock-in/', views.stock_in, name='stock_in'),

    path('suppliers/', views.suppliers, name='suppliers'),
    path('suppliers/<int:id>/edit/', views.edit_supplier, name='edit_supplier'),

    path('categories/', views.categories, name='categories'),
    path('categories/<int:id>/edit/', views.edit_category, name='edit_category'),
    path('categories/<int:id>/delete/', views.delete_category, name='delete_category'),
    path('reports/', views.reports, name='reports'),
]
