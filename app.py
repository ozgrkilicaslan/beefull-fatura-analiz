"""Beefull Streamlit giriş noktası."""
import streamlit as st
from ui.components import header
from ui import page_analysis, page_tariffs, page_yekdem, page_payments
from config.auth import AUTH_ENABLED, ADMIN_LOCK_ENABLED

st.set_page_config(page_title='Beefull Fatura Analizi',page_icon='🐝',layout='wide')
if AUTH_ENABLED or ADMIN_LOCK_ENABLED:
    st.error('Erişim kontrolü henüz yapılandırılmadı.')
    st.stop()
st.session_state.setdefault('history',[])
header()
tabs=st.tabs(['Fatura ve Komisyon Analizi','Tarife ve Vergi Oranları','YEKDEM Yönetimi','Ödeme Takvimi'])
for tab, page in zip(tabs,[page_analysis,page_tariffs,page_yekdem,page_payments]):
    with tab: page.render()
