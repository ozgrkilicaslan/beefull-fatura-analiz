"""Beefull Streamlit giriş noktası."""
import streamlit as st
from ui.components import header
from ui import page_analysis, page_tariffs, page_yekdem, page_payments

st.set_page_config(page_title='Beefull Fatura Analizi',page_icon='🐝',layout='wide')
st.session_state.setdefault('history',[])
header()
tabs=st.tabs(['Fatura & Komisyon Analizi','Kaynak / Bedeller','YEKDEM Yönetimi','Tedarik Ödemeleri (Bilgi)'])
for tab, page in zip(tabs,[page_analysis,page_tariffs,page_yekdem,page_payments]):
    with tab: page.render()
