# tracker/urls.py
from django.urls import path, include
from . import views
from rest_framework.routers import DefaultRouter

router = DefaultRouter()
router.register(r'transactions', views.TransactionViewSet, basename='transaction')  # ✅ Fixed basename issue

urlpatterns = [
    path('', views.index, name='index'),
    path('export/csv/', views.export_transactions_csv, name='export_csv'),
    path('export/pdf/', views.export_transactions_pdf, name='export_pdf'),
    path('export/html-pdf/', views.export_pdf, name='export_pdf_template'),
    path('api/', include(router.urls)),  # ✅ include API routes
]