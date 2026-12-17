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
    assert wb.sheetnames == ['Anasayfa','Grafikler','Ağırlık ve Kaynaklar','PTF Saatlik Detay']
    assert s['F23'].value == "='PTF Saatlik Detay'!E3"
    assert s['F24'].value == "='Ağırlık ve Kaynaklar'!D3"
    assert 'SUMPRODUCT' in wb['Ağırlık ve Kaynaklar']['D3'].value
    assert 'AVERAGE' in wb['PTF Saatlik Detay']['E3'].value
    charts=wb['Grafikler']._charts
    assert len(charts)==2 and len(s._charts)==0
    assert charts[0].type=='bar' and charts[0].legend is None
    assert charts[0].anchor._from.row==4 and charts[1].anchor._from.row==30
    labels=charts[1].dataLabels
    assert labels.showPercent and labels.showLeaderLines
    assert not any((labels.showCatName,labels.showVal,labels.showSerName,labels.showLegendKey))
    assert wb['Grafikler']['U3'].value=="='Anasayfa'!D23"
    assert load_workbook(BytesIO(export_comparison_excel([{'Ad':'Örnek'}]))).active['A2'].value=='Örnek'

def test_pdf():
    g=FaturaGirdisi(100,1000,1000,100,200,.05,.2)
    b=export_pdf(g,hesapla(g),{'musteri':'İşçi Çağrı'})
    assert b.startswith(b'%PDF-') and b.rstrip().endswith(b'%%EOF')


def test_saatlik_kayitlar_ve_agirliklar():
    g=FaturaGirdisi(100,1000,1500,200,300,.05,.2)
    rows=[{'Dönem':'2026-01','Gün Sayısı':10,'YEKDEM (TL/MWh)':100,'Kaynak':'EPDK','Gerçekleşen':None,'EPDK':100,'CK':None},{'Dönem':'2026-02','Gün Sayısı':10,'YEKDEM (TL/MWh)':300,'Kaynak':'CK','Gerçekleşen':None,'EPDK':None,'CK':300}]
    rates=[{'Tarife Başlangıç':'2026-01-01','Dönem Açıklaması':'Geçerli','Gün Sayısı':20,'Dağıtım (TL/MWh)':300}]
    wb=load_workbook(BytesIO(export_excel(g,ptf_saatleri=[('2026-01-01',0,1000),('2026-01-01',1,2000)],yekdem_rows=rows,dagitim_rows=rates)))
    assert wb['PTF Saatlik Detay']['C7'].value==1000
    assert wb['PTF Saatlik Detay']['C8'].value==2000
    assert wb['PTF Saatlik Detay']['E3'].value=='=AVERAGE(C7:C8)'
    assert 'B6:B7' in wb['Ağırlık ve Kaynaklar']['D3'].value
    assert wb['Ağırlık ve Kaynaklar']['G6'].value==100


def test_negatif_komisyonda_grafik_serisi():
    g=FaturaGirdisi(100,1,1000,100,200,.05,.2)
    wb=load_workbook(BytesIO(export_excel(g)))
    graph=wb['Grafikler']
    assert graph['U8'].value=="='Anasayfa'!D31"
    assert graph['V8'].value=="=MAX(0,U8*'Anasayfa'!$B$11)"
    assert graph._charts[1].anchor._from.row-graph._charts[0].anchor._from.row>=26
