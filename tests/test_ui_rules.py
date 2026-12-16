import pytest
from ui.page_tariffs import apply_taxes, tax_rows
from ui.page_yekdem import selected_value
from ui.components import figures

def test_vergi_yuzdesi_ve_dogrulama():
    groups=[{'ad':'X','sinif':'X','terim':'T','gerilim':'AG','btv':.05,'kdv':.2,'epdk_ad':'X'}]
    rows=tax_rows(groups,{'X':1000})
    assert rows[0]['BTV (%)']==5 and rows[0]['Dağıtım Bedeli (TL/kWh)']==1
    rows[0]['BTV (%)']=12.5
    assert apply_taxes(groups,rows)[0]['btv']==.125
    rows[0]['KDV (%)']=101
    with pytest.raises(ValueError): apply_taxes(groups,rows)

def test_otomatik_kaynak():
    assert selected_value({'gerceklesen':0,'ck':4,'epdk':3})==(0,'Gerçekleşen')
    assert selected_value({'gerceklesen':None,'ck':4,'epdk':3})==(4,'CK Tahmini')

def test_negatif_komisyonda_grafik_kalir():
    result={'E20':2,'E21':1,'E22':1,'E23':.1,'E24':.2,'E27':-.01,'E28':-.01,'E29':-.3,'E17':.1}
    _,pie=figures(result,100)
    assert 'Net Komisyon' not in pie.data[0].labels
    assert sum(pie.data[0].values)>0
