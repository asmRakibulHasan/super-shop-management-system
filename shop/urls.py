from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    path('new-sale/', views.new_sale, name='new_sale'),
    path('sales/', views.sales, name='sales'),

    path('products/', views.products, name='products'),
    path('stock-in/', views.stock_in, name='stock_in'),
    path('suppliers/', views.suppliers, name='suppliers'),
    path('categories/', views.categories, name='categories'),
    path('reports/', views.reports, name='reports'),
]
