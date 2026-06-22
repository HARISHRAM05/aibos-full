def test_circuit_breaker_init():
    from core.circuit_breaker import circuit_breaker
    assert hasattr(circuit_breaker, 'frozen_tenants')
    assert isinstance(circuit_breaker.frozen_tenants, set)

def test_frozen_tenants_empty_initially():
    from core.circuit_breaker import circuit_breaker
    circuit_breaker.frozen_tenants.clear()
    assert len(circuit_breaker.frozen_tenants) == 0

def test_freeze_tenant():
    from core.circuit_breaker import circuit_breaker
    circuit_breaker.frozen_tenants.add("test-tenant-cb")
    assert "test-tenant-cb" in circuit_breaker.frozen_tenants

def test_unfreeze_tenant():
    from core.circuit_breaker import circuit_breaker
    circuit_breaker.frozen_tenants.add("test-tenant-cb")
    circuit_breaker.frozen_tenants.discard("test-tenant-cb")
    assert "test-tenant-cb" not in circuit_breaker.frozen_tenants