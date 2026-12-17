"""CK tahmin çalışma kitabının aylık YEKDEM tablosunu okur."""
import re
from openpyxl import load_workbook


def ck_yekdem_oku(source) -> dict[str, dict[str, float]]:
    """Her senaryoda I/J dönem ve L sütunundaki TL/MWh değerlerini alır."""
    wb=load_workbook(source, data_only=True, read_only=True)
    result={}
    try:
        for ws in wb:
            name=re.sub(r"[ _]+", " ", ws.title.lower()).strip()
            match=re.fullmatch(r"ck senaryo ([12])",name)
            if not match: continue
            key='ck_senaryo_'+match.group(1); months={}
            for row in ws.iter_rows(min_row=2, min_col=9, max_col=12, values_only=True):
                month,year,_,value=row
                if isinstance(month,int) and 1<=month<=12 and isinstance(year,int) and 2000<=year<=2100 and isinstance(value,(float,int)):
                    period=f'{year:04}-{month:02}'
                    if period in months and months[period] != float(value): raise ValueError(f'Tekrarlanan CK dönemi: {period}')
                    months[period]=float(value)
            if not months: raise ValueError(f'{ws.title} için aylık YEKDEM bulunamadı.')
            result[key]=months
        if set(result)!={'ck_senaryo_1','ck_senaryo_2'}: raise ValueError('İki CK senaryo sayfası da gereklidir.')
        return result
    finally:
        wb.close()
