"""Canlı formüllü analiz ve karşılaştırma çalışma kitapları."""
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.chart import BarChart, DoughnutChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.styles import Border, Side
from uuid import uuid4
from datetime import date
from openpyxl.utils import get_column_letter
from config.settings import SHOW_SAVINGS_SIMULATOR, SHOW_WATERFALL_CHART

def guvenli_metin(value):
    if isinstance(value, str) and value.startswith(('=', '+', '-', '@', '\t', '\r')):
        return "'" + value
    return value

def bicim(wb):
    for ws in wb:
        ws.freeze_panes = 'A2'
        ws.sheet_view.zoomScale = 100
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.orientation = 'landscape'
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        for cell in ws[1]:
            cell.fill = PatternFill('solid', fgColor='111827')
            cell.font = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.font = Font(name='Calibri', size=11)
                c.border = Border(bottom=Side(style='hair', color='E7DFCF'))
                if c.row % 2 == 0: c.fill = PatternFill('solid',fgColor='FAF8F3')
        for col in ws.columns:
            ws.column_dimensions[get_column_letter(col[0].column)].width = min(48, max(16, max(len(str(c.value or '')) for c in col)+2))

def export_excel(g, meta=None, agirliklar=None, *, ptf_saatleri=None, yekdem_rows=None, dagitim_rows=None, payments=None, hedef_orani=.03):
    meta, agirliklar = meta or {}, agirliklar or []
    w = Workbook(); s = w.active; s.title='Anasayfa'
    s.append(['Beefull Fatura ve Komisyon Analizi'])
    for r,label,key in [(2,'Müşteri Adı','musteri'),(3,'Hesap No','hesap'),(4,'Tesisat No','tesisat'),(5,'ETSO','etso'),(7,'İlk Okuma','ilk'),(8,'Son Okuma','son'),(9,'Abone Grubu','grup')]:
        s.cell(r,1,label); s.cell(r,2,guvenli_metin(str(meta.get(key,''))))
        if r in (3,4,5): s.cell(r,2).number_format='@'
    for r,label,val in [(11,'Tüketim (kWh)',g.tuketim),(13,'Fatura toplamı',g.fatura),(14,'Güç',g.guc),(15,'Reaktif',g.reaktif),(16,'Güç aşım',g.asim),(17,'Diğer',g.diger)]:
        s.cell(r,1,label); s.cell(r,2,val)
    s['E5']='BTV'; s['F5']=g.btv; s['E6']='KDV'; s['F6']=g.kdv
    for cell, value in {'A18':'Kalem','D18':'Birim Fiyat (TL/kWh)','E18':'Toplam Tutar (TL)','F18':'Fatura Payı / Kaynak','G18':'Fatura Payı'}.items():
        s[cell]=value
    for r,label,formula in [(19,'Brüt fatura','=B13/B11'),(20,'Enerji dışı bedeller (KDV dahil)','=(SUM(B14:B17)*(1+$F$6))/$B$11'),(21,'Net enerji','=D19-D20'),(23,'PTF','=F23/1000'),(24,'YEKDEM','=F24/1000'),(25,'Dağıtım','=F25/1000'),(26,'BTV','=(D23+D24)*$F$5'),(27,'KDV','=(D23+D24+D25+D26)*$F$6'),(28,'Brüt komisyon / kalan marj','=D21-SUM(D23:D27)'),(29,'Komisyon KDV','=D28-D28/(1+$F$6)'),(30,'Komisyon BTV','=(D28-D29)-(D28-D29)/(1+$F$5)'),(31,'Net komisyon','=D28-D29-D30'),(32,'Komisyon oranı','=IF((D23+D24)>0,D31/(D23+D24),0)')]:
        s.cell(r,1,label); s.cell(r,4,formula)
        if r != 32: s.cell(r,5,f'=D{r}*$B$11'); s.cell(r,6 if r not in (23,24,25) else 7,f'=E{r}/$B$13')
    s['F23']="='PTF Saatlik Detay'!E3"; s['F24']="='Ağırlık ve Kaynaklar'!D3"; s['F25']="='Ağırlık ve Kaynaklar'!E3"; s['D32'].number_format='0.00%'
    for row in (7,8):
        try: s.cell(row,2,date.fromisoformat(s.cell(row,2).value))
        except (ValueError, TypeError): pass
    s['A10']='Okuma Gün Sayısı'; s['B10']='=IF(AND(ISNUMBER(B7),ISNUMBER(B8)),B8-B7+1,0)'
    s['A12']='Enerji Dışı Toplam'; s['B12']='=SUM(B14:B17)'
    s['I2']='KOMİSYON ORANI'; s['I3']='=D32'; s['I3'].number_format='0.00%'
    s['K2']='NET KOMİSYON (TL/kWh)'; s['K3']='=D31'
    s['M2']='TOPLAM NET KOMİSYON'; s['M3']='=E31'
    s['O2']='NET ENERJİ BİRİM FİYATI'; s['O3']='=D21'
    s['I7']='Analiz ID'; s['J7']=str(uuid4())[:8]; s['I8']='Rapor Tarihi'; s['J8']=date.today(); s['J8'].number_format='DD.MM.YYYY'
    s['I5']='Müşteri'; s['J5']=guvenli_metin(meta.get('musteri','')); s['I6']='YEKDEM Kaynağı'; s['J6']=guvenli_metin(meta.get('yekdem_modu',''))
    if SHOW_SAVINGS_SIMULATOR:
        s['A35']='HEDEF KOMİSYON TASARRUF SİMÜLASYONU'; s['A36']='Hedef Komisyon Oranı'; s['D36']=hedef_orani; s['D36'].number_format='0.00%'
        for row,label,formula in [(37,'Hedef Net Komisyon (TL/kWh)', '=(D23+D24)*D36'),(38,'Birim Tasarruf (TL/kWh)','=D31-D37'),(39,'Dönemlik Net Tasarruf (TL)','=D38*B11'),(40,'Vergiler Dahil Fatura Tasarrufu (TL)','=D39*(1+F5)*(1+F6)'),(41,'Tahmini Yıllık Tasarruf (TL)','=D40*12')]:
            s.cell(row,1,label); s.cell(row,4,formula)
        s['D36'].fill=PatternFill('solid',fgColor='FFF2CC')
    a=w.create_sheet('Ağırlık ve Kaynaklar')
    ys=yekdem_rows or [{'Dönem':'Özet','Gün Sayısı':1,'YEKDEM (TL/MWh)':g.yekdem,'Kaynak':'Özet değer'}]
    a.append(['Beefull · Ağırlık ve Kaynaklar']); a['A3']='Ağırlıklı ortalamalar'
    a['D3']='=IF(SUM(B6:B{0})=0,0,SUMPRODUCT(B6:B{0},D6:D{0})/SUM(B6:B{0}))'.format(5+len(ys))
    a.cell(5,1,'Dönem'); a.cell(5,2,'Gün Sayısı'); a.cell(5,3,'Ağırlık'); a.cell(5,4,'YEKDEM (TL/MWh)'); a.cell(5,5,'Kaynak'); a.cell(5,6,'Gerçekleşen'); a.cell(5,7,'EPDK Tahmini'); a.cell(5,8,'CK Senaryo 1'); a.cell(5,9,'CK Senaryo 2')
    for i,row in enumerate(ys,6):
        a.cell(i,1,guvenli_metin(row['Dönem'])); a.cell(i,2,row['Gün Sayısı']); a.cell(i,3,f'=B{i}/SUM(B6:B{5+len(ys)})'); a.cell(i,4,row['YEKDEM (TL/MWh)']); a.cell(i,5,guvenli_metin(row['Kaynak'])); a.cell(i,6,row.get('Gerçekleşen')); a.cell(i,7,row.get('EPDK')); a.cell(i,8,row.get('CK Senaryo 1',row.get('CK'))); a.cell(i,9,row.get('CK Senaryo 2'))
    start=a.max_row+3
    for col,label in enumerate(['Tarife Başlangıç','Açıklama','Gün Sayısı','Ağırlık','Dağıtım (TL/MWh)','Dağıtım (TL/kWh)'],1): a.cell(start,col,label)
    ds=dagitim_rows or [{'Tarife Başlangıç':'Özet','Dönem Açıklaması':'Özet değer','Gün Sayısı':1,'Dağıtım (TL/MWh)':g.dagitim}]
    first=start+1; last=start+len(ds)
    a['E3']=f'=IF(SUM(C{first}:C{last})=0,0,SUMPRODUCT(C{first}:C{last},E{first}:E{last})/SUM(C{first}:C{last}))'
    for i,row in enumerate(ds,first):
        a.cell(i,1,guvenli_metin(row['Tarife Başlangıç'])); a.cell(i,2,guvenli_metin(row['Dönem Açıklaması'])); a.cell(i,3,row['Gün Sayısı']); a.cell(i,4,f'=C{i}/SUM(C{first}:C{last})'); a.cell(i,5,row['Dağıtım (TL/MWh)']); a.cell(i,6,f'=E{i}/1000')
    p=w.create_sheet('PTF Saatlik Detay'); p.append(['Beefull · Saatlik PTF Kaynağı']); p['A2']='Kaynak'; p['B2']='EPİAŞ' if ptf_saatleri else 'Özel / özet değer'; p['D2']='Ortalama PTF (TL/MWh)'
    lastptf=6+max(1,len(ptf_saatleri or [])); p['A4']='Kapsanan gün'; p['B4']=len({x[0] for x in (ptf_saatleri or [])}); p['C4']='Toplam kayıt'; p['D4']=f'=COUNT(C7:C{lastptf})'; p['A5']='Minimum'; p['B5']=f'=MIN(C7:C{lastptf})'; p['C5']='Maksimum'; p['D5']=f'=MAX(C7:C{lastptf})'
    p['A6']='Tarih'; p['B6']='Saat'; p['C6']='PTF (TL/MWh)'
    for item in (ptf_saatleri or [('', '', g.ptf)]): p.append([guvenli_metin(item[0]),item[1],item[2]])
    p['E3']=f'=AVERAGE(C7:C{lastptf})'
    graph=w.create_sheet('Grafikler',1)
    graph['A1']='Beefull · Grafikler ve Kaynak Özeti'
    graph['T2']='Maliyet Bileşeni'; graph['U2']='Birim Fiyat (TL/kWh)'; graph['V2']='Pozitif Tutar (TL)'
    for i,(name,formula) in enumerate([('PTF Enerji',"='Anasayfa'!D23"),('Dağıtım Bedeli',"='Anasayfa'!D25"),('YEKDEM',"='Anasayfa'!D24"),('Toplam Vergiler',"=SUM('Anasayfa'!D26:D27,'Anasayfa'!D29:D30)"),('Enerji Dışı Bedeller',"='Anasayfa'!D20"),('Net Komisyon',"='Anasayfa'!D31")],3):
        graph.cell(i,20,name); graph.cell(i,21,formula); graph.cell(i,22,f"=MAX(0,U{i}*'Anasayfa'!$B$11)")
    if SHOW_WATERFALL_CHART:
        chart=BarChart(); chart.type='bar'; chart.width=18; chart.height=12; chart.legend=None
        chart.title='Birim Fiyat Kırılımı (TL/kWh)'; chart.dataLabels=DataLabelList(); chart.dataLabels.showVal=True; chart.dataLabels.numFmt='0.000'
        chart.add_data(Reference(graph,min_col=21,min_row=2,max_row=8),titles_from_data=True); chart.set_categories(Reference(graph,min_col=20,min_row=3,max_row=8)); graph.add_chart(chart,'B5')
    chart2=DoughnutChart(); chart2.width=18; chart2.height=12; chart2.title='Fatura Maliyet Dağılımı'
    chart2.legend.position='r'; chart2.dataLabels=DataLabelList(); chart2.dataLabels.showPercent=True
    chart2.dataLabels.showCatName=False; chart2.dataLabels.showVal=False; chart2.dataLabels.showSerName=False
    chart2.dataLabels.showLegendKey=False; chart2.dataLabels.showLeaderLines=True
    chart2.add_data(Reference(graph,min_col=22,min_row=2,max_row=8),titles_from_data=True); chart2.set_categories(Reference(graph,min_col=20,min_row=3,max_row=8)); graph.add_chart(chart2,'B31' if SHOW_WATERFALL_CHART else 'B5')
    bicim(w)
    for cell in s[2]:
        cell.fill=PatternFill('solid',fgColor='F5B700'); cell.font=Font(name='Calibri',size=11,bold=True,color='17365D')
    for address in ('I3','K3','M3','O3'):
        s[address].fill=PatternFill('solid',fgColor='FFF2CC'); s[address].font=Font(name='Calibri',size=11,bold=True,color='17365D')
    for row, description in {19:'Fatura toplamı / tüketim',20:'KDV dahil enerji dışı bedeller / tüketim',21:'Brüt fiyat − enerji dışı bedeller',23:'Saatlik PTF ortalaması',24:'Gün ağırlıklı YEKDEM',25:'Gün ağırlıklı dağıtım',26:'PTF ve YEKDEM üzerinden BTV',27:'Baz maliyetler üzerinden KDV',28:'Net enerji − baz maliyet ve vergiler',29:'Komisyon KDV payı',30:'Komisyon BTV payı',31:'Brüt marj − komisyon vergileri',32:'Net komisyon / enerji maliyeti'}.items(): s.cell(row,2,description)
    if SHOW_SAVINGS_SIMULATOR: s['D36'].fill=PatternFill('solid',fgColor='FFF2CC')
    for cell in s[18]:
        cell.fill=PatternFill('solid',fgColor='F5B700'); cell.font=Font(name='Calibri',size=11,bold=True,color='111827')
    for r in list(range(19,22))+list(range(23,32)):
        s.cell(r,4).number_format='#,##0.0000'; s.cell(r,5).number_format='#,##0.00'
        s.cell(r,7 if r in (23,24,25) else 6).number_format='0.00%'
    for r in (5,6): s.cell(r,6).number_format='0.00%'
    for row in s.iter_rows(min_row=2):
        for cell in row:
            if isinstance(cell.value,(float,int)) or cell.data_type=='f': cell.alignment=Alignment(horizontal='right')
    out=BytesIO(); w.save(out); return out.getvalue()

def export_comparison_excel(rows):
    w=Workbook(); s=w.active; s.title='Kıyaslama'
    if rows:
        keys=list(rows[0]); s.append(keys)
        for row in rows: s.append([guvenli_metin(row.get(k)) for k in keys])
    else: s.append(['Kıyaslama'])
    bicim(w); out=BytesIO(); w.save(out); return out.getvalue()


def export_bulk_excel(items: list[dict], errors: list[dict] | None = None) -> bytes:
    """Toplu raporu bağımsız rapor modülünden üretir."""
    from exports.bulk_exporter import export_bulk_excel as exporter
    return exporter(items,errors)
