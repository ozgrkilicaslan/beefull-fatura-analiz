from datetime import date
import pandas as pd
import streamlit as st
from services.data_store import oku, yaz
from services.epdk_parsers import karar_oku
from services.epias_client import cached_yekdem, credentials, EpiasError
from ui.page_tariffs import download

def render():
    st.subheader('YEKDEM Yönetimi')
    data=oku('yekdem.json')
    upload=st.file_uploader('EPDK kurul kararı yükle',type=['docx'])
    if upload:
        try:
            decision=karar_oku(upload)
            st.write(f"Karar {decision['karar_no']} — {decision['karar_tarihi']}")
            st.write(decision['aylar'])
            if st.button('Kurul kararını uygula'):
                for month,val in decision['aylar'].items(): data.setdefault(month,{'gerceklesen':None,'epdk':None,'ck':None})['epdk']=val
                yaz('yekdem.json',data); st.rerun()
        except Exception as e: st.error(f'Karar okunamadı: {e}')
    if st.button("EPİAŞ API'den Güncelle"):
        try:
            user,pw=credentials(); values=cached_yekdem(date.fromisoformat(min(data)+'-01'),date.fromisoformat(max(data)+'-01'),user,pw)
            for month,val in values.items(): data.setdefault(month,{'gerceklesen':None,'epdk':None,'ck':None})['gerceklesen']=val
            if not values: st.warning('EPİAŞ kayıt döndürmedi.')
            else: yaz('yekdem.json',data); st.success(f'{len(values)} ay güncellendi.'); st.rerun()
        except EpiasError as e: st.error(str(e))
    year=st.number_input('Eklenecek yıl',min_value=2000,max_value=2100,value=2028,step=1)
    if st.button('Yıl ekle'):
        for m in range(1,13): data.setdefault(f'{year}-{m:02}',{'gerceklesen':None,'epdk':None,'ck':None})
        yaz('yekdem.json',data); st.rerun()
    df=pd.DataFrame([{'ay':k,**v} for k,v in sorted(data.items())])
    edited=st.data_editor(df,disabled=['ay'],hide_index=True,key='yek_editor')
    if st.button('YEKDEM tablosunu kaydet'):
        result={}
        for row in edited.to_dict('records'):
            result[row['ay']]={k:(None if pd.isna(row[k]) else float(row[k])) for k in ('gerceklesen','epdk','ck')}
        if any(v is not None and v<0 for r in result.values() for v in r.values()): st.error('YEKDEM negatif olamaz.')
        else: yaz('yekdem.json',result); st.success('Kaydedildi.')
    download('yekdem.json',data,'YEKDEM JSON İndir (GitHub için)')
