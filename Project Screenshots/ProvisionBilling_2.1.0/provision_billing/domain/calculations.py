from decimal import Decimal, ROUND_HALF_UP
D=Decimal
def money(v): return D(str(v)).quantize(D("0.01"),rounding=ROUND_HALF_UP)
def qty(v): return D(str(v)).quantize(D("0.001"),rounding=ROUND_HALF_UP)
def tax_from_inclusive(total, rate): return money(D(total)*D(rate)/(D(100)+D(rate))) if D(rate) else D("0.00")
def line_calc(quantity, price, discount=0, rate=0, inclusive=True):
    gross=money(D(quantity)*D(price)); disc=money(discount); net=money(gross-disc)
    tax=tax_from_inclusive(net,rate) if inclusive else money(net*D(rate)/100)
    taxable=money(net-tax) if inclusive else net
    return {"gross":gross,"discount":disc,"taxable":taxable,"tax":tax,"total":money(net)}
