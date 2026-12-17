"""YEKDEM verilerinin yönetimi."""
from datetime import date
import pandas as pd
import streamlit as st
from services.data_store import oku, yaz
from services.epdk_parsers import karar_oku
from services.epias_client import cached_yekdem, credentials, EpiasError
from ui.page_tariffs import download
from ui.components import show_table
from core.formatting import parse_tr_number

def selected_value(row, mode='otomatik'):
    names={'gerceklesen':'Gerçekleşen','epdk':'EPDK Tahmini','ck':'CK Tahmini'}
    if mode=='otomatik' and row.get('gerceklesen') is not None: return row['gerceklesen'],names['gerceklesen']
    if mode in ('otomatik','max'):
        choices=[(row[k],names[k]) for k in ('ck','epdk') if row.get(k) is not None]
        return max(choices,key=lambda x:x[0]) if choices else (None,'Veri yok')
    return row.get(mode),names.get(mode,'Veri yok')

def render():
    st.subheader('YEKDEM Yönetimi')
    data=oku('yekdem.json')
    upload=st.file_uploader('EPDK Kurul Kararı Yükle',type=['docx'])
    if upload:
        try:
            decision=karar_oku(upload)
            st.write(f"Karar {decision['karar_no']} — {decision['karar_tarihi']}")
            show_table(pd.DataFrame([{'Dönem':k,'EPDK Tahmini (TL/MWh)':v} for k,v in decision['aylar'].items()]))
            if st.button('Kurul Kararını Uygula'):
                for month,val in decision['aylar'].items(): data.setdefault(month,{'gerceklesen':None,'epdk':None,'ck':None})['epdk']=val
                yaz('yekdem.json',data); st.rerun()
        except Exception: st.error('Kurul kararı okunamadı. Dosyanın biçimini kontrol edin.')
    update_year=st.selectbox('Güncellenecek Yıl',sorted({int(month[:4]) for month in data}),index=0)
    if st.button('EPİAŞ Verilerini Güncelle'):
        try:
            user,pw=credentials(); values=cached_yekdem(date(update_year,1,1),date(update_year,12,31),user,pw)
            for month,val in values.items(): data.setdefault(month,{'gerceklesen':None,'epdk':None,'ck':None})['gerceklesen']=val
            if not values: st.warning('Seçilen yıl için açıklanmış YEKDEM verisi bulunamadı.')
            else: yaz('yekdem.json',data); st.success(f'{len(values)} ay güncellendi.'); st.rerun()
        except EpiasError: st.error('Piyasa verileri alınamadı. Bağlantınızı ve hesap bilgilerinizi kontrol edin.')
    year=st.number_input('Eklenecek Yıl',min_value=2000,max_value=2100,value=2028,step=1)
    if st.button('Yıl Ekle'):
        for m in range(1,13): data.setdefault(f'{year}-{m:02}',{'gerceklesen':None,'epdk':None,'ck':None})
        yaz('yekdem.json',data); st.rerun()
    rows=[]
    for month,row in sorted(data.items()):
        value,source=selected_value(row)
        rows.append({'Dönem':month,'Gerçekleşen YEKDEM (TL/MWh)':row['gerceklesen'],'EPDK Tahmini (TL/MWh)':row['epdk'],'CK Tahmini (TL/MWh)':row['ck'],'Aktif Otomatik Değer':value,'Kullanılan Kaynak':source})
    if st.session_state.get('theme_mode') == 'dark':
        show_table(rows)
        month=st.selectbox('Düzenlenecek Dönem',list(sorted(data)),key='dark_yek_month')
        values={}
        for field,label in [('gerceklesen','Gerçekleşen YEKDEM'),('epdk','EPDK Tahmini'),('ck','CK Tahmini')]:
            current=data[month].get(field)
            values[field]=st.text_input(label, value='' if current is None else str(current).replace('.',','),key='dark_'+field+'_'+month)
        if st.button('YEKDEM Tablosunu Kaydet'):
            try:
                parsed={k:(parse_tr_number(v) if v.strip() else None) for k,v in values.items()}
                if any(v is not None and v<0 for v in parsed.values()): raise ValueError()
                data[month]=parsed; yaz('yekdem.json',data); st.success('YEKDEM tablosu kaydedildi.')
            except ValueError: st.error('YEKDEM değerleri geçerli ve negatif olmayan sayılar olmalıdır.')
    else:
        edited=st.data_editor(pd.DataFrame(rows),disabled=['Dönem','Aktif Otomatik Değer','Kullanılan Kaynak'],hide_index=True,key='yek_editor')
        if st.button('YEKDEM Tablosunu Kaydet'):
            result={}
            for row in edited.to_dict('records'):
                result[row['Dönem']]={k:(None if pd.isna(row[col]) else float(row[col])) for k,col in [('gerceklesen','Gerçekleşen YEKDEM (TL/MWh)'),('epdk','EPDK Tahmini (TL/MWh)'),('ck','CK Tahmini (TL/MWh)')]}
            if any(v is not None and v<0 for r in result.values() for v in r.values()): st.error('YEKDEM değerleri negatif olamaz.')
            else: yaz('yekdem.json',result); st.success('YEKDEM tablosu kaydedildi.')
    with st.expander('Yedekleme ve Veri Dışa Aktarım'):
        download('yekdem.json',data,'YEKDEM Yedeğini İndir')
