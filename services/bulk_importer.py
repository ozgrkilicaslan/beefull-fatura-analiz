"""Toplu fatura çalışma kitabını satır hatalarını ayırarak okur."""
from datetime import date,datetime
from openpyxl import load_workbook
from core.formatting import parse_tr_number
from exports.bulk_template import HEADERS


def _date(value):
    if isinstance(value,datetime): return value.date()
    if isinstance(value,date): return value
    for fmt in ('%d.%m.%Y','%Y-%m-%d'):
        try: return datetime.strptime(str(value).strip(),fmt).date()
        except ValueError: pass
    raise ValueError('Tarih GG.AA.YYYY veya YYYY-AA-GG biçiminde olmalıdır.')


def _number(value, optional=False):
    if value is None or value=='':
        if optional: return 0.0
        raise ValueError('Zorunlu sayısal alan boş.')
    return float(value) if isinstance(value,(int,float)) and not isinstance(value,bool) else parse_tr_number(str(value))


def import_bulk(source, groups: list[dict]) -> tuple[list[dict],list[dict]]:
    wb=load_workbook(source,read_only=True,data_only=True)
    try:
        ws=wb['Faturalar'] if 'Faturalar' in wb else wb.active
        group_names={g['ad'] for g in groups}; valid=[]; errors=[]; header=None
        for n,row in enumerate(ws.iter_rows(values_only=True),1):
            if not any(v is not None and str(v).strip() for v in row): continue
            if header is None:
                cells={str(v).strip():i for i,v in enumerate(row) if v is not None}
                if all(h in cells for h in HEADERS): header=cells
                continue
            def value(label):
                idx=header[label]; return row[idx] if idx<len(row) else None
            customer=str(value(HEADERS[0]) or '').strip()
            try:
                first,last=_date(value(HEADERS[4])),_date(value(HEADERS[5])); group=str(value(HEADERS[6]) or '').strip()
                if last<first: raise ValueError('Son okuma tarihi ilk okumadan önce olamaz.')
                if group not in group_names: raise ValueError('Geçersiz abone grubu.')
                consumption,total=_number(value(HEADERS[7])),_number(value(HEADERS[8]))
                costs=[_number(value(h),True) for h in HEADERS[9:13]]
                if consumption<=0 or total<=0: raise ValueError('Tüketim ve fatura sıfırdan büyük olmalıdır.')
                if min(costs[:3])<0: raise ValueError('Güç, reaktif ve aşım bedelleri negatif olamaz.')
                valid.append(dict(row=n,musteri=customer,hesap=str(value(HEADERS[1]) or ''),tesisat=str(value(HEADERS[2]) or ''),etso=str(value(HEADERS[3]) or ''),ilk=first,son=last,grup=group,tuketim=consumption,fatura=total,guc=costs[0],reaktif=costs[1],asim=costs[2],diger=costs[3]))
            except (ValueError,TypeError,OverflowError) as exc: errors.append({'Satır No':n,'Müşteri Adı':customer,'Hata Sebebi':str(exc)})
        if header is None: raise ValueError('Fatura sütun başlıkları bulunamadı.')
        return valid,errors
    finally: wb.close()
