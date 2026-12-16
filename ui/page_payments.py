import streamlit as st
from services.data_store import oku

def render():
    st.subheader('Tedarik Ödemeleri (Bilgi)')
    data=oku('tedarik_odemeleri.json')
    yil=st.selectbox('Yıl',list(range(2026,2036)))
    for rule in data['kurallar']: st.info(rule)
    st.dataframe([r for r in data['kayitlar'] if r['ay'].startswith(str(yil))],hide_index=True,use_container_width=True)
