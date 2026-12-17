"""Canlı formüllü portföy ve toplu fatura raporu."""
from io import BytesIO
from openpyxl import Workbook
from openpyxl.chart import DoughnutChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.utils import get_column_letter
from exports.bulk_template import HEADERS
from exports.excel_exporter import bicim,guvenli_metin

KEYS=['E16','E17','E18','E20','E21','E22','E23','E24','E26','E27','E28','E29']
LABELS=['Brüt Fatura','Enerji Dışı','Net Enerji','PTF','YEKDEM','Dağıtım','BTV','KDV','Brüt Komisyon','Komisyon KDV','Komisyon BTV','Net Komisyon']


def export_bulk_excel(items: list[dict], errors: list[dict] | None=None) -> bytes:
    """Her fatura ve portföy toplamı Excel formülleri ile oluşturulur."""
    if not items: raise ValueError('Dışa aktarılacak fatura yok.')
    w=Workbook(); summary=w.active;summary.title='Portföy Özeti'; ws=w.create_sheet('Toplu Fatura Analizi'); sources=w.create_sheet('Dönem ve Piyasa Kaynakları')
    summary.append(['Beefull · Portföy Özeti']); ws.append(['Beefull · Toplu Fatura Analizi']); ws.append(HEADERS+['BTV','KDV','PTF','YEKDEM','Dağıtım']+LABELS+['Toplam Net Komisyon','Komisyon Oranı'])
    for i,item in enumerate(items,3):
        row=item['input'];g=item['g'];values=[row['musteri'],row['hesap'],row['tesisat'],row['etso'],row['ilk'],row['son'],row['grup'],g.tuketim,g.fatura,g.guc,g.reaktif,g.asim,g.diger,g.btv,g.kdv,g.ptf,g.yekdem,g.dagitim]
        for col,value in enumerate(values,1): ws.cell(i,col,guvenli_metin(value))
        formulas=[f'=I{i}/H{i}',f'=SUM(J{i}:M{i})*(1+O{i})/H{i}',f'=S{i}-T{i}',f'=P{i}/1000',f'=Q{i}/1000',f'=R{i}/1000',f'=(V{i}+W{i})*N{i}',f'=(V{i}+W{i}+X{i}+Y{i})*O{i}',f'=U{i}-SUM(V{i}:Z{i})',f'=AA{i}-AA{i}/(1+O{i})',f'=(AA{i}-AB{i})-(AA{i}-AB{i})/(1+N{i})',f'=AA{i}-AB{i}-AC{i}',f'=AD{i}*H{i}',f'=IF(V{i}+W{i}=0,0,AD{i}/(V{i}+W{i}))']
        for col,formula in enumerate(formulas,19): ws.cell(i,col,formula)
        for col in (2,3,4): ws.cell(i,col).number_format='@'
        for col in (5,6): ws.cell(i,col).number_format='DD.MM.YYYY'
        for col in (14,15,32): ws.cell(i,col).number_format='0.00%'
    last=2+len(items); total=last+1
    ws.cell(total,1,'TOPLAM / AĞIRLIKLI ORTALAMA');ws.cell(total,8,f'=SUM(H3:H{last})');ws.cell(total,9,f'=SUM(I3:I{last})');ws.cell(total,31,f'=SUM(AE3:AE{last})');ws.cell(total,32,f'=IF(SUMPRODUCT(H3:H{last},V3:V{last}+W3:W{last})=0,0,AE{total}/SUMPRODUCT(H3:H{last},V3:V{last}+W3:W{last}))')
    ws.freeze_panes='H3';ws.auto_filter.ref=f'A2:AF{last}'
    summary['A2']='Toplam Tüketim';summary['B2']=f"='Toplu Fatura Analizi'!H{total}";summary['A3']='Toplam Fatura';summary['B3']=f"='Toplu Fatura Analizi'!I{total}";summary['A4']='Net Komisyon';summary['B4']=f"='Toplu Fatura Analizi'!AE{total}";summary['A5']='Ağırlıklı Komisyon Oranı';summary['B5']=f"='Toplu Fatura Analizi'!AF{total}";summary['B5'].number_format='0.00%'
    for i,(key,label) in enumerate(zip(KEYS,LABELS),8):
        col=get_column_letter(19+KEYS.index(key));summary.cell(i,1,label);summary.cell(i,2,f"=SUMPRODUCT('Toplu Fatura Analizi'!H3:H{last},'Toplu Fatura Analizi'!{col}3:{col}{last})/B2");summary.cell(i,3,f'=B{i}*$B$2');summary.cell(i,4,f'=C{i}/$B$3')
    summary['A20']='Komisyon Oranı';summary['B20']='=B5'
    components=[('PTF','=C11'),('YEKDEM','=C12'),('Dağıtım','=C13'),('Vergiler','=SUM(C14:C15,C17:C18)'),('Enerji Dışı','=C9'),('Net Komisyon','=C19')]
    for i,(name,formula) in enumerate(components,24): summary.cell(i,1,name);summary.cell(i,2,f'=MAX(0,{formula[1:]})')
    chart=DoughnutChart();chart.title='Portföy Fatura Maliyet Dağılımı';chart.width=18;chart.height=12;chart.legend.position='r';chart.dataLabels=DataLabelList();chart.dataLabels.showPercent=True;chart.dataLabels.showVal=False;chart.dataLabels.showCatName=False;chart.add_data(Reference(summary,min_col=2,min_row=24,max_row=29));chart.set_categories(Reference(summary,min_col=1,min_row=24,max_row=29));summary.add_chart(chart,'G8')
    sources.append(['İlk Okuma','Son Okuma','PTF (TL/MWh)','Saat Sayısı','YEKDEM (TL/MWh)','YEKDEM Kaynağı','Abone Grubu','Dağıtım (TL/MWh)'])
    seen=set()
    for item in items:
        row=item['input'];g=item['g'];key=(row['ilk'],row['son'],row['grup'],g.ptf,g.yekdem,g.dagitim)
        if key not in seen: sources.append([row['ilk'],row['son'],g.ptf,len(item['hours']),g.yekdem,item['mode'],row['grup'],g.dagitim]);seen.add(key)
    if errors:
        err=w.create_sheet('Hatalı Satırlar');err.append(['Satır No','Müşteri Adı','Hata Sebebi'])
        for row in errors: err.append([guvenli_metin(row.get(k)) for k in ('Satır No','Müşteri Adı','Hata Sebebi')])
    bicim(w);ws.freeze_panes='H3';out=BytesIO();w.save(out);return out.getvalue()
