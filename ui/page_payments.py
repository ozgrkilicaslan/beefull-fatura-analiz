"""Tedarik ödeme takvimi."""
from datetime import date
import streamlit as st
from services.data_store import oku
from ui.components import show_table

def payment_rows(records):
    titles={'yekdem':'YEKDEM Ödeme Tarihi','dagitim':'Dağıtım Ödeme Tarihi','btv':'BTV Ödeme Tarihi','kalan':'Kalan Bakiye Tarihi'}
    return [{'Tüketim Ayı':row['ay'],**{label:date.fromisoformat(row[key]).strftime('%d.%m.%Y') for key,label in titles.items()}} for row in records]

def render():
    st.subheader('Ödeme Takvimi')
    data=oku('tedarik_odemeleri.json')
    yil=st.selectbox('Yıl',list(range(2026,2036)))
    for rule in data['kurallar']: st.info(rule)
    show_table(payment_rows([r for r in data['kayitlar'] if r['ay'].startswith(str(yil))]))
