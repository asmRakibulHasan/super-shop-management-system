from django.contrib import admin
from .models import Category, Supplier, Product, StockIn, Sale, SaleItem

admin.site.register(Category)
admin.site.register(Supplier)
admin.site.register(Product)
admin.site.register(StockIn)
admin.site.register(Sale)
admin.site.register(SaleItem)
