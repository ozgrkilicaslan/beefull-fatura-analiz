from datetime import date
from services.epias_client import EpiasClient, EpiasError
import pytest

class Response:
    def __init__(self,status=200,text='',data=None): self.status_code=status; self.text=text; self.data=data
    def raise_for_status(self):
        if self.status_code>=400:
            import requests
            raise requests.HTTPError()
    def json(self): return self.data

class Session:
    def __init__(self): self.cas=0; self.calls=0
    def post(self,url,**kwargs):
        if 'tickets' in url:
            self.cas+=1
            return Response(text='TGT-'+str(self.cas))
        self.calls+=1
        if self.calls==1: return Response(status=401)
        return Response(data={'items':[{'date':'2026-10-01T00:00:00+03:00','price':100},{'date':'2026-10-01T00:00:00+03:00','price':100},{'date':'2026-10-01T01:00:00+03:00','price':300}]})

def test_401_tekrar_ve_eksik():
    s=Session(); c=EpiasClient('test','test',s)
    avg,warning,hours=c.ptf(date(2026,10,1),date(2026,10,2))
    assert s.cas==2 and s.calls==2 and avg==200 and hours==2
    assert '1 günün verisi çekildi, kalan 1 gün' in warning
    c.post('endpoint',{})
    assert s.cas==2

def test_bilgi_eksik():
    with pytest.raises(EpiasError): EpiasClient(None,None,Session()).authenticate()

def test_yekdem_versiyon_ve_alan():
    c=EpiasClient('x','y'); c.post=lambda *_: {'items':[{'period':'2026-10-01','version':'2026-11-01','supplierUnitCost':10,'unitCost':999},{'period':'2026-10-01','version':'2026-12-01','supplierUnitCost':20,'unitCost':999}]}
    assert c.yekdem(date(2026,10,1),date(2026,10,31))=={'2026-10':20}

def test_sayfalama_ve_saat_alani():
    c=EpiasClient('x','y')
    def post(path, body):
        page=body['page']['number']
        return {'items':[{'date':'2026-10-01T00:00:00+03:00','hour':f'0{page-1}:00','price':page*100}], 'page':{'total':2}}
    c.post=post
    avg,_,count=c.ptf(date(2026,10,1),date(2026,10,1))
    assert avg==150 and count==2
