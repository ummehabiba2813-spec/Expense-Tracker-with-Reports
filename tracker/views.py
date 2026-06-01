# tracker/views.py
from django.shortcuts import render, redirect
from django.http import HttpResponse, FileResponse
from django.template.loader import get_template
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from .models import Transaction, Category
from .serializers import TransactionSerializer
from rest_framework import viewsets, filters
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.permissions import IsAuthenticated
from xhtml2pdf import pisa
from reportlab.pdfgen import canvas
import csv
import io

# ✅ Web Interface
@login_required
def index(request):
    if request.method == "POST":
        title = request.POST['title']
        amount = float(request.POST['amount'])
        t_type = request.POST['type']
        category_name = request.POST['category']
        date = request.POST['date']
        notes = request.POST.get('notes', '')

        # ✅ Auto-create category by name
        category, _ = Category.objects.get_or_create(name=category_name)

        Transaction.objects.create(
            user=request.user,
            title=title,
            amount=amount,
            type=t_type,
            category=category,
            date=date,
            notes=notes
        )
        return redirect('index')

    transactions = Transaction.objects.filter(user=request.user).order_by('-date')
    income_total = sum(t.amount for t in transactions if t.type == 'Income')
    expense_total = sum(t.amount for t in transactions if t.type == 'Expense')

    return render(request, 'tracker/index.html', {
        'transactions': transactions,
        'income_total': income_total,
        'expense_total': expense_total
    })

# ✅ Export CSV
@login_required
def export_transactions_csv(request):
    transactions = Transaction.objects.filter(user=request.user)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="transactions.csv"'

    writer = csv.writer(response)
    writer.writerow(['Title', 'Amount', 'Type', 'Category', 'Date', 'Notes'])

    for t in transactions:
        writer.writerow([t.title, t.amount, t.type, t.category.name if t.category else '', t.date, t.notes])

    return response

# ✅ Export PDF (with ReportLab)
@login_required
def export_transactions_pdf(request):
    transactions = Transaction.objects.filter(user=request.user)

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer)
    p.setFont("Helvetica", 12)
    p.drawString(200, 800, "Transaction Report")

    y = 750
    for t in transactions:
        line = f"{t.date} - {t.title} - {t.amount} - {t.type} - {t.category.name if t.category else ''}"
        p.drawString(50, y, line)
        y -= 20
        if y < 50:
            p.showPage()
            y = 800

    p.save()
    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename='transactions.pdf')

# ✅ REST API ViewSet
class TransactionViewSet(viewsets.ModelViewSet):
    queryset = Transaction.objects.all()  # ✅ Added queryset for router basename
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['category', 'type', 'date']
    search_fields = ['title', 'notes']

    def get_queryset(self):
        return Transaction.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

# ✅ Export PDF using HTML Template (Optional)
@login_required
def export_pdf(request):
    transactions = Transaction.objects.filter(user=request.user)
    template_path = 'tracker/pdf_template.html'
    context = {'transactions': transactions}
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="transactions.pdf"'
    template = get_template(template_path)
    html = template.render(context)
    pisa_status = pisa.CreatePDF(html, dest=response)
    if pisa_status.err:
        return HttpResponse('Error generating PDF', status=500)
    return response