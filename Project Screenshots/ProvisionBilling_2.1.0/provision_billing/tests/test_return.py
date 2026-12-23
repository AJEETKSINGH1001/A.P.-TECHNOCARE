# Return flow is exercised through the service in full application integration tests.
def test_return_module_imports():
    from services.return_service import ReturnService
    assert ReturnService
