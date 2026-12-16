"""Türkçe Unicode destekli tek sayfa rapor."""
from io import BytesIO
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4

def tr(value, digits=2):
    return f'{value:,.{digits}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')

def export_pdf(g, result, meta=None):
    paths = ['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 'C:/Windows/Fonts/arial.ttf', 'C:/Windows/Fonts/calibri.ttf']
    font = next((x for x in paths if Path(x).is_file()), None)
    if not font: raise RuntimeError('Türkçe karakterler için Unicode TTF yazı tipi bulunamadı.')
    pdfmetrics.registerFont(TTFont('BeefullUnicode',font))
    out=BytesIO(); c=canvas.Canvas(out,pagesize=A4)
    c.setFillColorRGB(.067,.094,.153); c.rect(0,780,595,62,fill=1,stroke=0)
    c.setFillColorRGB(1,.78,.12); c.setFont('BeefullUnicode',18); c.drawString(35,800,'BEEFULL | Fatura Analiz Özeti')
    c.setFillColorRGB(.067,.094,.153); c.setFont('BeefullUnicode',11)
    meta=meta or {}
    lines=[f"Müşteri: {meta.get('musteri','')}", f"Dönem: {meta.get('ilk','')} – {meta.get('son','')}", f"Abone grubu: {meta.get('grup','')}", f'Tüketim: {tr(g.tuketim)} kWh', f'Fatura: {tr(g.fatura)} TL', f"Komisyon oranı: %{tr(result['E30']*100)}", f"Net komisyon: {tr(result['E29'],6)} TL/kWh", f"Toplam net komisyon: {tr(result['toplam_komisyon'])} TL"]
    y=745
    for line in lines: c.drawString(40,y,line); y-=28
    c.showPage(); c.save(); return out.getvalue()
