from datetime import date
from io import BytesIO
from pathlib import Path
import pytest
from openpyxl import load_workbook
from exports.bulk_template import export_template,HEADERS
from exports.excel_exporter import export_bulk_excel
from services.bulk_importer import import_bulk
from services.data_store import oku,yekdem_ortalama
from services.epdk_parsers import karar_oku,karar_birlestir
from services.ck_parser import ck_yekdem_oku
from core.batch_processor import analiz_et,portfoy_ozet


def test_decisions_and_ck():
    root=Path(__file__).resolve().parents[1]/'Gerekli'
    if not list(root.glob('*.docx')) or not list(root.glob('2026-2027*.xlsx')): pytest.skip('Yerel kaynak dosyaları bulunamadı.')
    decisions=sorted((karar_oku(f) for f in root.glob('*.docx')),key=lambda d:d['karar_tarihi'])
    data={}
    for d in decisions: karar_birlestir(data,d)
    assert data['2026-01']['epdk']==274.89 and data['2026-04']['epdk']==574.54 and data['2026-07']['epdk']==423.99
    karar_birlestir(data,decisions[0]);assert data['2026-07']['epdk']==423.99
    scenarios=ck_yekdem_oku(next(root.glob('2026-2027*.xlsx')))
    assert scenarios['ck_senaryo_1']['2026-01']==162.789
    assert scenarios['ck_senaryo_1']['2027-01']==268.998 and scenarios['ck_senaryo_2']['2027-01']==180.704
    for key,values in scenarios.items():
        for month,value in values.items(): data.setdefault(month,{})[key]=value
    assert yekdem_ortalama(date(2027,1,1),date(2027,1,31),data,'ck_senaryo_2')==pytest.approx(180.704)
    assert yekdem_ortalama(date(2026,4,1),date(2026,4,30),data,'epdk')==pytest.approx(574.54)


def test_bulk_fifty_and_formula():
    groups=oku('abone_gruplari.json'); template=export_template(groups);wb=load_workbook(BytesIO(template));ws=wb['Faturalar']
    assert len(HEADERS)==13 and len(wb['Abone Grupları ve Kılavuz']['A'])==17 and len(ws.data_validations.dataValidation)==1
    for n in range(5,53):
        for col in range(1,14): ws.cell(n,col,ws.cell(3,col).value)
    ws.cell(53,1,'Hatalı');ws.cell(53,5,date(2026,10,1));ws.cell(53,6,date(2026,10,31));ws.cell(53,7,groups[0]['ad']);ws.cell(53,8,0);ws.cell(53,9,100)
    # İki örnek ve 48 kopya, hepsi aynı döneme getirilir.
    ws.cell(4,5,date(2026,10,1));ws.cell(4,6,date(2026,10,31))
    buffer=BytesIO();wb.save(buffer);buffer.seek(0);rows,errors=import_bulk(buffer,groups)
    assert len(rows)==50 and len(errors)==1
    calls=[]
    def ptf(first,last): calls.append((first,last));return 2925,None,[(first.isoformat(),0,2925)]
    items,extra=analiz_et(rows,groups,oku('dagitim_tarifeleri.json'),oku('yekdem.json'),'epdk',ptf)
    assert len(items)==50 and not extra and len(calls)==1
    portfolio=portfoy_ozet(items);expected=sum(x['result']['toplam_komisyon'] for x in items)/sum((x['g'].ptf+x['g'].yekdem)/1000*x['g'].tuketim for x in items)
    assert portfolio['result']['E30']==pytest.approx(expected)
    out=load_workbook(BytesIO(export_bulk_excel(items,errors)))
    assert out.sheetnames==['Portföy Özeti','Toplu Fatura Analizi','Dönem ve Piyasa Kaynakları','Hatalı Satırlar']
    assert out['Toplu Fatura Analizi']['S3'].value=='=I3/H3'
    assert out['Portföy Özeti']['B5'].value.startswith('=') and len(out['Portföy Özeti']._charts)==1
