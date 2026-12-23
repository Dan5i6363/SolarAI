from hardware.schema import TelemetryValidator
from hardware.adapter import MockHardwareAdapter

def test_telemetry_valid_json():
    val = TelemetryValidator()
    raw = '{"timestamp": 12345, "irradiance": 850, "voltage": 18.2, "current": 1.05, "power": 19.1, "temperature": 25.4, "mppt_reference_voltage": 18.1}'
    is_valid, q, pkt, msg = val.validate(raw)
    assert is_valid
    assert q == "VALID"
    assert pkt.power == 19.1

def test_telemetry_valid_csv():
    val = TelemetryValidator()
    raw = '12345,850,18.2,1.05,19.1,25.4,18.1'
    is_valid, q, pkt, msg = val.validate(raw)
    assert is_valid
    assert q == "VALID"
    assert pkt.voltage == 18.2

def test_telemetry_missing_field():
    val = TelemetryValidator()
    raw = '{"timestamp": 12345, "irradiance": 850, "voltage": 18.2, "current": 1.05, "temperature": 25.4, "mppt_reference_voltage": 18.1}'
    is_valid, q, pkt, msg = val.validate(raw)
    assert not is_valid
    assert "Missing required field: power" in msg

def test_telemetry_malformed_json():
    val = TelemetryValidator()
    raw = '{"timestamp": 12345, "irradiance": 850, "voltage": 18.2,'
    is_valid, q, pkt, msg = val.validate(raw)
    assert not is_valid
    assert "Malformed data" in msg

def test_telemetry_nan_infinity():
    val = TelemetryValidator()
    raw = {"timestamp": 12345, "irradiance": float('nan'), "voltage": 18.2, "current": 1.05, "power": 19.1, "temperature": 25.4, "mppt_reference_voltage": 18.1}
    is_valid, q, pkt, msg = val.validate(raw)
    assert not is_valid
    assert "NaN or Infinity" in msg

def test_telemetry_negative_irradiance():
    val = TelemetryValidator()
    raw = {"timestamp": 12345, "irradiance": -50.0, "voltage": 18.2, "current": 1.05, "power": 19.1, "temperature": 25.4, "mppt_reference_voltage": 18.1}
    is_valid, q, pkt, msg = val.validate(raw)
    assert not is_valid
    assert "cannot be negative" in msg

def test_telemetry_stale_timestamp():
    val = TelemetryValidator()
    raw1 = {"timestamp": 12345, "irradiance": 850, "voltage": 18.2, "current": 1.05, "power": 19.1, "temperature": 25.4, "mppt_reference_voltage": 18.1}
    val.validate(raw1)
    
    # Send same or older timestamp
    raw2 = {"timestamp": 12345, "irradiance": 850, "voltage": 18.2, "current": 1.05, "power": 19.1, "temperature": 25.4, "mppt_reference_voltage": 18.1}
    is_valid, q, pkt, msg = val.validate(raw2)
    assert is_valid
    assert q == "WARNING"
    assert "Stale or duplicate" in msg

def test_telemetry_suspicious_power():
    val = TelemetryValidator()
    raw = {"timestamp": 12346, "irradiance": 850, "voltage": 18.2, "current": 0.0, "power": 0.0, "temperature": 25.4, "mppt_reference_voltage": 18.1}
    is_valid, q, pkt, msg = val.validate(raw)
    assert is_valid
    assert q == "WARNING"
    assert "Suspicious zero power" in msg

def test_telemetry_duplicate_sequence():
    val = TelemetryValidator()
    raw1 = {"timestamp": 1, "irradiance": 850, "voltage": 18.2, "current": 1.05, "power": 19.1, "temperature": 25.4, "mppt_reference_voltage": 18.1, "sequence_number": 5}
    val.validate(raw1)
    raw2 = {"timestamp": 2, "irradiance": 850, "voltage": 18.2, "current": 1.05, "power": 19.1, "temperature": 25.4, "mppt_reference_voltage": 18.1, "sequence_number": 5}
    is_valid, q, pkt, msg = val.validate(raw2)
    assert is_valid
    assert q == "WARNING"
    assert "Duplicate sequence" in msg

def test_mock_adapter():
    payloads = [
        '{"timestamp": 1, "irradiance": 850, "voltage": 18.2, "current": 1.05, "power": 19.1, "temperature": 25.4, "mppt_reference_voltage": 18.1}',
        'malformed'
    ]
    adapter = MockHardwareAdapter(payloads)
    
    # Not connected yet
    is_val, q, pkt, msg = adapter.read()
    assert not is_val
    assert q == "DISCONNECTED"
    
    adapter.connect()
    
    # Valid
    is_val, q, pkt, msg = adapter.read()
    assert is_val
    assert pkt.power == 19.1
    assert adapter.packets_received == 1
    
    # Malformed
    is_val, q, pkt, msg = adapter.read()
    assert not is_val
    assert "Malformed data" in msg
    
    # Empty
    is_val, q, pkt, msg = adapter.read()
    assert not is_val
    assert q == "WARNING"
    
    adapter.disconnect()
    is_val, q, pkt, msg = adapter.read()
    assert q == "DISCONNECTED"
