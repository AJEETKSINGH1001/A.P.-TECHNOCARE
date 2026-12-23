from services.payment_service import PaymentService
def test_split():
    p=PaymentService(); seen,paid,total,due=p.validate(1000,[{'method':'cash','amount':400},{'method':'upi','amount':600}]); assert paid==1000 and due==0
def test_partial():
    _,paid,_,due=PaymentService().validate(1000,[{'method':'cash','amount':700}]); assert paid==700 and due==300
