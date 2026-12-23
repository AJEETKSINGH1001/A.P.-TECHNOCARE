class PaymentProvider:
    def initiate(self, amount, reference): raise NotImplementedError
    def confirm(self, external_id): raise NotImplementedError
class ManualUPIProvider(PaymentProvider):
    def initiate(self, amount, reference): return {"status":"pending","amount":str(amount),"reference":reference}
    def confirm(self, external_id): raise RuntimeError("Manual UPI requires cashier confirmation; no provider confirmation is available.")
