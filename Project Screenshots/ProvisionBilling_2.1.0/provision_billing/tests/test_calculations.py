from decimal import Decimal
from domain.calculations import line_calc
def test_tax_inclusive():
    r=line_calc(2,100,10,18,True); assert r['gross']==Decimal('200.00'); assert r['discount']==Decimal('10.00'); assert r['total']==Decimal('190.00'); assert r['tax']==Decimal('28.98')
def test_discount_rounding(): assert str(line_calc('1.5','10.10','0.05',0,False)['total'])=='15.10'
