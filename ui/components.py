"""Ortak görsel bileşenler ve grafikler."""
import streamlit as st
import plotly.graph_objects as go
from config.theme import CSS, LOGO
from services.epias_client import credentials

def tr(sayi, basamak=2):
    return f'{sayi:,.{basamak}f}'.replace(',','X').replace('.',',').replace('X','.')

def header():
    st.markdown(CSS, unsafe_allow_html=True)
    user, password = credentials()
    st.markdown(f'<div style="display:flex;align-items:center;gap:15px">{LOGO}<div><h1 style="margin:0">Beefull</h1><span>Elektrik Fatura & Komisyon Analizi</span></div></div>', unsafe_allow_html=True)
    if st.session_state.get('epias_verified'):
        st.caption('EPİAŞ API: Hazır')
    else:
        st.caption('EPİAŞ: bilgiler tanımlı, bağlantı henüz doğrulanmadı' if user and password else 'EPİAŞ: bilgiler tanımlı değil')

def grafikler(r):
    labels=['PTF','YEKDEM','Dağıtım','Baz BTV','Baz KDV','Komisyon KDV','Komisyon BTV','Net Komisyon','Net Enerji','Enerji Dışı','Brüt Fatura']
    vals=[r['E20'],r['E21'],r['E22'],r['E23'],r['E24'],r['E27'],r['E28'],r['E29'],0,r['E17'],0]
    fig=go.Figure(go.Waterfall(x=labels,y=vals,measure=['relative']*8+['total','relative','total'], connector={'line':{'color':'#CBD5E1'}}, increasing={'marker':{'color':'#F5B700'}}, decreasing={'marker':{'color':'#10B981'}}, totals={'marker':{'color':'#111827'}}))
    fig.update_layout(title='Birim Fiyat Kırılımı',yaxis_title='TL/kWh')
    st.plotly_chart(fig, use_container_width=True)
    parcalar=[r['E20'],r['E21'],r['E22'],r['E23']+r['E24']+r['E27']+r['E28'],r['E29'],r['E17']]
    if all(x>=0 for x in parcalar):
        pie=go.Figure(go.Pie(labels=['PTF','YEKDEM','Dağıtım','Vergiler','Net Komisyon','Enerji Dışı'],values=parcalar,hole=.58))
        pie.update_layout(title='Toplam Fatura Maliyet Dağılımı')
        st.plotly_chart(pie, use_container_width=True)
    else: st.info('Negatif bileşen bulunduğundan halka grafiği gösterilmiyor.')
