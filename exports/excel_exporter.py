"""Canlı formüllü analiz ve karşılaştırma çalışma kitapları."""
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

def guvenli_metin(value):
    if isinstance(value, str) and value.startswith(('=', '+', '-', '@', '\t', '\r')):
        return "'" + value
    return value

def bicim(wb):
    for ws in wb:
        ws.freeze_panes = 'A2'
        ws.sheet_view.zoomScale = 100
        for cell in ws[1]:
            cell.fill = PatternFill('solid', fgColor='111827')
            cell.font = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
        for row in ws.iter_rows(min_row=2):
            for c in row: c.font = Font(name='Calibri', size=11)
        for col in ws.columns:
            ws.column_dimensions[get_column_letter(col[0].column)].width = min(48, max(16, max(len(str(c.value or '')) for c in col)+2))

def export_excel(g, meta=None, agirliklar=None):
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
    s['F23']=g.ptf; s['F24']=g.yekdem; s['F25']=g.dagitim; s['D32'].number_format='0.00%'
    a=w.create_sheet('Ağırlık ve Takvim'); a.append(['Tür','Dönem','Gün','Değer / Ödeme tarihi'])
    for row in agirliklar: a.append(list(row))
    bicim(w)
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
