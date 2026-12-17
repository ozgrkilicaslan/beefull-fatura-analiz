"""Tarife ve vergi yönetimi."""
import json
from datetime import date
import pandas as pd
import streamlit as st
from services.data_store import oku, yaz
from services.epdk_parsers import tarife_oku
from ui.components import show_table
from core.formatting import format_tr_number

def download(ad, data, label):
    st.download_button(label,json.dumps(data,ensure_ascii=False,indent=2),file_name=ad,mime='application/json')

def tax_rows(gruplar, bedeller):
    return [{'Abone Grubu':g['ad'],'Tarife Sınıfı':g['sinif'],'Terim Yapısı':g['terim'],'Gerilim':g['gerilim'],'BTV (%)':g['btv']*100,'KDV (%)':g['kdv']*100,'Dağıtım Bedeli (TL/MWh)':bedeller[g['ad']],'Dağıtım Bedeli (TL/kWh)':bedeller[g['ad']]/1000,'EPDK Karşılığı':g['epdk_ad']} for g in gruplar]

def apply_taxes(gruplar, rows):
    by_name={row['Abone Grubu']:row for row in rows}
    if set(by_name)!={g['ad'] for g in gruplar}: raise ValueError('Abone grupları değiştirilemez.')
    rates={}
    for group in gruplar:
        row=by_name[group['ad']]
        for col,key in [('BTV (%)','btv'),('KDV (%)','kdv')]:
            value=float(row[col])
            if not 0 <= value <= 100: raise ValueError('BTV ve KDV oranları %0 ile %100 arasında olmalıdır.')
            rates[(group['ad'],key)]=value/100
    for group in gruplar:
        for key in ('btv','kdv'): group[key]=rates[(group['ad'],key)]
    return gruplar

def render():
    """Yürürlükteki tarife ve vergileri tek tabloda gösterir."""
    st.subheader('Tarife ve Vergi Oranları')
    groups=oku('abone_gruplari.json'); periods=oku('dagitim_tarifeleri.json')
    dates=sorted((p['baslangic'] for p in periods),reverse=True)
    selected=st.selectbox('Tarife Dönemi',dates)
    current=next(p for p in periods if p['baslangic']==selected)
    a,b=st.columns(2);a.metric('Abone Grubu',str(len(groups)));b.metric('Yürürlük Tarihi',date.fromisoformat(selected).strftime('%d.%m.%Y'))
    rows=tax_rows(groups,current['bedeller'])
    for row in rows:
        row.pop('EPDK Karşılığı',None)
        for col in ('BTV (%)','KDV (%)','Dağıtım Bedeli (TL/MWh)','Dağıtım Bedeli (TL/kWh)'): row[col]=format_tr_number(row[col],4 if 'kWh)' in col else 2)
    show_table(rows)
    with st.expander('Yeni EPDK Tarife Tablosu Yükle (.xlsx)'):
        upload=st.file_uploader('EPDK Tarife Tablosu',type=['xlsx'])
        if upload:
            try:
                parsed,values=tarife_oku(upload,groups)
                start=st.date_input('Geçerlilik Başlangıcı',value=parsed or date.today())
                if st.button('Tarife Dönemini Ekle'):
                    periods=[p for p in periods if p['baslangic']!=start.isoformat()]+[{'baslangic':start.isoformat(),'bedeller':values}]
                    yaz('dagitim_tarifeleri.json',periods);st.rerun()
            except ValueError as exc: st.error(str(exc))
