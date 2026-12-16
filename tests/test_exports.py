from io import BytesIO
from openpyxl import load_workbook
from core.calculator import FaturaGirdisi, hesapla
from exports.excel_exporter import export_excel, export_comparison_excel
from exports.pdf_exporter import export_pdf

def test_excel_formuller():
    g=FaturaGirdisi(100,1000,1000,100,200,.05,.2)
    wb=load_workbook(BytesIO(export_excel(g,{'hesap':'00123'})),data_only=False)
    s=wb['Anasayfa']
    assert s['D19'].value=='=B13/B11'
    assert s['D20'].value=='=(SUM(B14:B17)*(1+$F$6))/$B$11'
    assert s['D31'].value=='=D28-D29-D30'
    assert s['D32'].value=='=IF((D23+D24)>0,D31/(D23+D24),0)'
    assert s['B3'].value=='00123' and s['B3'].number_format=='@'
    assert 'Ağırlık ve Takvim' in wb.sheetnames
    assert load_workbook(BytesIO(export_comparison_excel([{'Ad':'Örnek'}]))).active['A2'].value=='Örnek'

def test_pdf():
    g=FaturaGirdisi(100,1000,1000,100,200,.05,.2)
    b=export_pdf(g,hesapla(g),{'musteri':'İşçi Çağrı'})
    assert b.startswith(b'%PDF-') and b.rstrip().endswith(b'%%EOF')
