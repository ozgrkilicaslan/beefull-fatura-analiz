"""Toplu fatura hesaplama altyapısı."""
from .calculator import FaturaGirdisi, hesapla


def toplu_hesapla(faturalar: list[FaturaGirdisi]) -> list[dict]:
    return [hesapla(fatura) for fatura in faturalar]


def analiz_et(rows: list[dict], groups: list[dict], tariffs: list[dict], yekdem_data: dict, mode: str, ptf_getter, manual_ptf=None, manual_yekdem=None, progress=None) -> tuple[list[dict], list[dict]]:
    """Dönem başına tek PTF isteğiyle faturaları bağımsız hesaplar."""
    from services.data_store import yekdem_ortalama, dagitim_ortalama
    by_group={g['ad']:g for g in groups}; cache={}; results=[]; errors=[]
    for index,row in enumerate(rows):
        try:
            period=(row['ilk'],row['son'])
            if manual_ptf is None:
                if period not in cache:
                    try: cache[period]=(ptf_getter(*period),None)
                    except Exception as exc: cache[period]=(None,str(exc))
                response,error=cache[period]
                if error: raise ValueError(error)
                ptf,warning,hours=response
            else: ptf,warning,hours=manual_ptf,None,[]
            yek=manual_yekdem if manual_yekdem is not None else yekdem_ortalama(*period,yekdem_data,mode)
            dist,old=dagitim_ortalama(*period,tariffs,row['grup']); group=by_group[row['grup']]
            g=FaturaGirdisi(row['tuketim'],row['fatura'],ptf,yek,dist,group['btv'],group['kdv'],row['guc'],row['reaktif'],row['asim'],row['diger'])
            results.append({'input':row,'g':g,'result':hesapla(g),'warning':warning,'old_tariff':old,'hours':hours,'mode':mode})
        except (ValueError,KeyError,TypeError) as exc: errors.append({'Satır No':row['row'],'Müşteri Adı':row['musteri'],'Hata Sebebi':str(exc)})
        if progress: progress((index+1)/len(rows))
    return results,errors


def portfoy_ozet(items: list[dict]) -> dict:
    """Toplam tutarlardan fiziksel ağırlıklı portföy değerlerini hesaplar."""
    consumption=sum(x['g'].tuketim for x in items); bill=sum(x['g'].fatura for x in items)
    if not consumption or not bill: raise ValueError('Hesaplanmış fatura bulunamadı.')
    keys=('E16','E17','E18','E20','E21','E22','E23','E24','E26','E27','E28','E29')
    result={key:sum(x['result'][key]*x['g'].tuketim for x in items)/consumption for key in keys}
    result['E30']=result['E29']/(result['E20']+result['E21']) if result['E20']+result['E21'] else 0.0
    result['toplam_komisyon']=result['E29']*consumption
    result['piyasa_alti_tedarik']=result['E29']<0
    return {'result':result,'tuketim':consumption,'fatura':bill}
