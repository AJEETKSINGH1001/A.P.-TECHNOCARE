from decimal import Decimal
from domain.calculations import money, tax_from_inclusive

class TaxService:
    """Configurable GST calculator. Historical transaction rows store the result."""
    def calculate(self, net, rate, inclusive=True, intra_state=True, cess_rate=0, utgst=False):
        net = Decimal(str(net)); rate = Decimal(str(rate)); cess_rate = Decimal(str(cess_rate))
        if inclusive:
            tax = tax_from_inclusive(net, rate)
            taxable = money(net - tax)
        else:
            taxable = money(net)
            tax = money(taxable * rate / Decimal('100'))
        cess = money(taxable * cess_rate / Decimal('100')) if cess_rate else Decimal('0.00')
        if intra_state:
            cgst = money(tax / 2)
            sgst = money(tax - cgst)
            igst = Decimal('0.00')
            utgst_amount = money(sgst) if utgst else Decimal('0.00')
            if utgst:
                sgst = Decimal('0.00')
        else:
            cgst = sgst = utgst_amount = Decimal('0.00')
            igst = tax
        return {'taxable': taxable, 'tax': tax, 'cgst': cgst, 'sgst': sgst,
                'igst': igst, 'utgst': utgst_amount, 'cess': cess,
                'total': money(net + (tax if not inclusive else 0) + cess)}
