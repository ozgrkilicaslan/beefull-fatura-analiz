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
    c.setFillColorRGB(.067,.094,.153); c.setFont('BeefullUnicode',10)
    meta=meta or {}
    lines=[f"Müşteri: {meta.get('musteri','')}",f"Hesap No: {meta.get('hesap','')}   Tesisat No: {meta.get('tesisat','')}   ETSO: {meta.get('etso','')}",f"Dönem: {meta.get('ilk','')} – {meta.get('son','')}",f"Abone grubu: {meta.get('grup','')}",f'Tüketim: {tr(g.tuketim)} kWh    Fatura: {tr(g.fatura)} TL']
    y=755
    for line in lines: c.drawString(38,y,line[:110]); y-=20
    boxes=[('Komisyon Oranı','%'+tr(result['E30']*100)),('Birim Komisyon',tr(result['E29'],4)+' TL/kWh'),('Toplam Komisyon',tr(result['toplam_komisyon'])+' TL')]
    for idx,(label,value) in enumerate(boxes):
        x=35+idx*177; c.setFillColorRGB(.97,.98,.99); c.roundRect(x,610,168,66,7,fill=1,stroke=0)
        c.setFillColorRGB(.29,.33,.41); c.setFont('BeefullUnicode',9); c.drawString(x+10,655,label)
        c.setFillColorRGB(.067,.094,.153); c.setFont('BeefullUnicode',12); c.drawString(x+10,629,value)
    c.setFillColorRGB(.96,.72,0); c.rect(35,574,525,25,fill=1,stroke=0)
    c.setFillColorRGB(.067,.094,.153); c.setFont('BeefullUnicode',10); c.drawString(45,582,'Maliyet Kırılımı'); c.drawRightString(550,582,'TL/kWh')
    for idx,(label,key) in enumerate([('PTF','E20'),('YEKDEM','E21'),('Dağıtım','E22'),('BTV','E23'),('KDV','E24'),('Brüt Komisyon','E26'),('Net Komisyon','E29'),('Net Enerji Birim Fiyatı','E18')]):
        yy=554-idx*24
        if idx%2==0: c.setFillColorRGB(.97,.98,.99); c.rect(35,yy-6,525,22,fill=1,stroke=0)
        c.setFillColorRGB(.067,.094,.153); c.drawString(45,yy,label); c.drawRightString(550,yy,tr(result[key],4))
    c.showPage(); c.save(); return out.getvalue()
