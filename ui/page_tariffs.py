import json
from datetime import date
import pandas as pd
import streamlit as st
from services.data_store import oku, yaz
from services.epdk_parsers import tarife_oku

def download(ad, data, label):
    st.download_button(label,json.dumps(data,ensure_ascii=False,indent=2),file_name=ad,mime='application/json')

def render():
    st.subheader('Kaynak / Bedeller')
    gruplar=oku('abone_gruplari.json'); periods=oku('dagitim_tarifeleri.json')
    st.caption('Vergi oranları ondalıktır: %5 = 0,05. Kayıtlar tüm oturumlarda paylaşılır.')
    edited=st.data_editor(pd.DataFrame(gruplar),disabled=['ad','sinif','terim','gerilim','dagitim','epdk_ad'],key='group_editor',hide_index=True)
    if st.button('Vergi oranlarını kaydet'):
        if any(not 0 <= float(x) <= 1 for x in list(edited['btv'])+list(edited['kdv'])): st.error('Vergiler 0 ile 1 arasında olmalıdır.')
        else: yaz('abone_gruplari.json',edited.to_dict('records')); st.success('Kaydedildi.')
    download('abone_gruplari.json',gruplar,'Abone grupları JSON İndir (GitHub için)')
    upload=st.file_uploader('EPDK tarife tablosu yükle',type=['xlsx'])
    if upload:
        try:
            parsed, values=tarife_oku(upload,gruplar)
            start=st.date_input('Algılanan geçerlilik tarihi',value=parsed or date.today())
            if st.button('Yüklenen tarifeyi kaydet'):
                periods=[p for p in periods if p['baslangic'] != start.isoformat()]+[{'baslangic':start.isoformat(),'bedeller':values}]
                yaz('dagitim_tarifeleri.json',periods); st.success('Tarife kaydedildi.'); st.rerun()
        except Exception as e: st.error(f'Tarife okunamadı: {e}')
    selected=st.selectbox('Tarife dönemi',sorted(p['baslangic'] for p in periods))
    current=next(p for p in periods if p['baslangic']==selected)
    df=pd.DataFrame([{'Abone Grubu':k,'TL/MWh':v} for k,v in current['bedeller'].items()])
    table=st.data_editor(df,disabled=['Abone Grubu'],hide_index=True,key='tariff_'+selected)
    if st.button('Dönem bedellerini kaydet'):
        vals=dict(zip(table['Abone Grubu'],table['TL/MWh']))
        if any(pd.isna(v) or v<0 for v in vals.values()) or vals.get('İletim') != 0: st.error('Bedeller negatif veya boş olamaz; İletim sıfır olmalıdır.')
        else: current['bedeller']=vals; yaz('dagitim_tarifeleri.json',periods); st.success('Kaydedildi.')
    yeni=st.date_input('Yeni dönem başlangıcı',value=date.today(),key='new_tariff')
    if st.button('Seçili tarifeden yeni dönem oluştur'):
        if yeni.isoformat() in [p['baslangic'] for p in periods]: st.error('Bu tarih zaten kayıtlı.')
        else: periods.append({'baslangic':yeni.isoformat(),'bedeller':current['bedeller'].copy()}); yaz('dagitim_tarifeleri.json',periods); st.rerun()
    if st.button('Seçili dönemi sil'):
        if len(periods)<2: st.error('Son dönem silinemez.')
        else: yaz('dagitim_tarifeleri.json',[p for p in periods if p['baslangic']!=selected]); st.rerun()
    download('dagitim_tarifeleri.json',periods,'Tarifeler JSON İndir (GitHub için)')
