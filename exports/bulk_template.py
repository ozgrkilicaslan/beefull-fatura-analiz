"""Toplu fatura giriş şablonu."""
from datetime import date
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.workbook.defined_name import DefinedName

HEADERS=['Müşteri Adı','Hesap No','Tesisat No','ETSO Kodu','İlk Okuma Tarihi','Son Okuma Tarihi','Abone Grubu','Tüketim (kWh)',"Fatura Toplamı (KDV'li - TL)","Güç Bedeli (KDV'siz - TL)","Reaktif Bedeli (KDV'siz - TL)","Güç Aşım Bedeli (KDV'siz - TL)","Diğer Bedel (KDV'siz - TL)"]


def export_template(groups: list[dict]) -> bytes:
    """17 abone grubu seçicili ve örnekli şablon döndürür."""
    wb=Workbook(); ws=wb.active; ws.title='Faturalar'; guide=wb.create_sheet('Abone Grupları ve Kılavuz')
    ws.append(['İlk ve son okuma dahildir; enerji dışı bedeller KDV hariç girilir.']); ws.append(HEADERS)
    for label,group,first,last in [('Örnek A',groups[0]['ad'],date(2026,10,1),date(2026,10,31)),('Örnek B',groups[1]['ad'],date(2026,11,1),date(2026,11,30))]:
        ws.append([label,'00123','00456','',first,last,group,10000,75000,0,0,0,0])
    for group in groups: guide.append([group['ad']])
    for i,text in enumerate(['İlk ve son tarih dahildir.','Tüketim ve fatura pozitif olmalıdır.','Enerji dışı bedeller KDV hariç girilir.','Kimlik alanlarını metin olarak girin.','Örnek satırları kendi faturalarınızla değiştirin.'],1): guide.cell(i,3,text)
    name=DefinedName('AboneGruplari',attr_text="'Abone Grupları ve Kılavuz'!$A$1:$A$"+str(len(groups)))
    wb.defined_names.add(name)
    validation=DataValidation(type='list',formula1='AboneGruplari',allow_blank=False);validation.showErrorMessage=True;validation.error='Listeden geçerli bir abone grubu seçin.';ws.add_data_validation(validation);validation.add('G3:G502')
    for cell in ws[2]: cell.fill=PatternFill('solid',fgColor='0F1D3A' if cell.column in (5,6,7,8,9) else '475569');cell.font=Font(name='Calibri',bold=True,color='FFFFFF')
    for row in ws.iter_rows(min_row=3,max_row=502):
        for cell in row[1:4]: cell.number_format='@'
        for cell in row[4:6]: cell.number_format='DD.MM.YYYY'
        for cell in row[7:13]: cell.number_format='#,##0.00'
    for c in range(1,14): ws.column_dimensions[__import__('openpyxl').utils.get_column_letter(c)].width=min(36,max(17,len(HEADERS[c-1])+3))
    guide.column_dimensions['A'].width=48;guide.column_dimensions['C'].width=60;ws.freeze_panes='H3';ws.auto_filter.ref='A2:M502'
    out=BytesIO();wb.save(out);return out.getvalue()
