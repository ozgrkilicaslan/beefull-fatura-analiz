"""Kurumsal arayüz bileşenleri."""
import streamlit as st
import plotly.graph_objects as go
from config.theme import CSS, LOGO
from services.epias_client import credentials

def tr(value, digits=2):
    return f'{value:,.{digits}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')

def status():
    user, password = credentials()
    if st.session_state.get('epias_verified'):
        text, color = 'Piyasa Verisi: Çevrimiçi', '#059669'
    elif user and password:
        text, color = 'Piyasa Verisi: Hazır', '#D97706'
    else:
        text, color = 'Piyasa Verisi: Bağlı Değil', '#64748B'
    st.session_state['status_slot'].markdown(f'<span style="color:{color};font-weight:600">● {text}</span>', unsafe_allow_html=True)

def header():
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(f'<div style="display:flex;align-items:center;gap:15px">{LOGO}<div><h1 style="margin:0">Beefull</h1><span>Elektrik Fatura ve Komisyon Analizi</span></div></div>', unsafe_allow_html=True)
    st.session_state['status_slot'] = st.empty()
    status()

def figures(r, tuketim=1):
    labels=['PTF','YEKDEM','Dağıtım','Baz BTV','Baz KDV','Komisyon KDV','Komisyon BTV','Net Komisyon','Net Enerji','Enerji Dışı','Brüt Fatura']
    vals=[r['E20'],r['E21'],r['E22'],r['E23'],r['E24'],r['E27'],r['E28'],r['E29'],0,r['E17'],0]
    fig=go.Figure(go.Waterfall(x=labels,y=vals,measure=['relative']*8+['total','relative','total'],increasing={'marker':{'color':'#F5B700'}},decreasing={'marker':{'color':'#059669'}},totals={'marker':{'color':'#111827'}}))
    fig.update_layout(title='Birim Fiyat Kırılımı (TL/kWh)',template='plotly_white',separators=',.',margin=dict(l=10,r=10,t=55,b=15))
    names=['PTF','YEKDEM','Dağıtım','Vergiler','Net Komisyon','Enerji Dışı']
    values=[r['E20'],r['E21'],r['E22'],r['E23']+r['E24']+r['E27']+r['E28'],r['E29'],r['E17']]
    positive=[(name,value*tuketim) for name,value in zip(names,values) if value>0]
    pie=go.Figure(go.Pie(labels=[p[0] for p in positive],values=[p[1] for p in positive],hole=.58))
    pie.update_layout(title='Fatura Maliyet Dağılımı (TL)',template='plotly_white',separators=',.',margin=dict(l=10,r=10,t=55,b=15))
    return fig,pie

def grafikler(r, tuketim=1):
    left,right=st.columns(2)
    a,b=figures(r,tuketim)
    with left: st.plotly_chart(a,config={'displayModeBar':False},use_container_width=True)
    with right:
        st.plotly_chart(b,config={'displayModeBar':False},use_container_width=True)
        if r['E29']<0: st.info('Piyasa altı iskonto nedeniyle komisyon negatif.')
