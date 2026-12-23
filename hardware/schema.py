import math
import json
import time
from dataclasses import dataclass, asdict
from typing import Optional, Tuple

@dataclass
class TelemetryPacket:
    timestamp: float
    irradiance: float
    voltage: float
    current: float
    power: float
    temperature: float
    mppt_reference_voltage: float
    source: str = ""
    device_id: str = ""
    sequence_number: int = 0
    received_at: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)

class TelemetryValidator:
    def __init__(self):
        self.last_sequence_number = -1
        self.last_timestamp = -1.0

    def validate(self, raw_data: str | dict, current_time: float = -1.0) -> Tuple[bool, str, Optional[TelemetryPacket], str]:
        """
        Validates raw telemetry data.
        Returns: (is_valid, quality, packet, message)
        quality can be 'VALID', 'WARNING', or 'INVALID'
        """
        if current_time < 0:
            current_time = time.time()
            
        data = raw_data
        if isinstance(raw_data, str):
            try:
                data = json.loads(raw_data)
            except json.JSONDecodeError:
                # Try simple CSV format if JSON fails
                # format: timestamp,irradiance,voltage,current,power,temperature,mppt_reference_voltage
                parts = raw_data.strip().split(',')
                if len(parts) >= 7:
                    try:
                        data = {
                            "timestamp": float(parts[0]),
                            "irradiance": float(parts[1]),
                            "voltage": float(parts[2]),
                            "current": float(parts[3]),
                            "power": float(parts[4]),
                            "temperature": float(parts[5]),
                            "mppt_reference_voltage": float(parts[6])
                        }
                    except ValueError:
                        return False, "INVALID", None, "Malformed CSV format: non-numeric data"
                else:
                    return False, "INVALID", None, "Malformed data: not JSON and not valid CSV"
        
        if not isinstance(data, dict):
            return False, "INVALID", None, "Data must be a dictionary or JSON object"

        # Check required fields
        required = ["timestamp", "irradiance", "voltage", "current", "power", "temperature", "mppt_reference_voltage"]
        for req in required:
            if req not in data:
                return False, "INVALID", None, f"Missing required field: {req}"

        # Validate numerics
        try:
            ts = float(data["timestamp"])
            irr = float(data["irradiance"])
            vol = float(data["voltage"])
            cur = float(data["current"])
            pwr = float(data["power"])
            temp = float(data["temperature"])
            mppt_ref = float(data["mppt_reference_voltage"])
        except (ValueError, TypeError):
            return False, "INVALID", None, "Required fields must be numeric"

        # Check NaNs and Infs
        for val, name in [(ts, "timestamp"), (irr, "irradiance"), (vol, "voltage"), (cur, "current"), (pwr, "power"), (temp, "temperature"), (mppt_ref, "mppt_ref")]:
            if math.isnan(val) or math.isinf(val):
                return False, "INVALID", None, f"Field {name} cannot be NaN or Infinity"

        # Logical constraints
        if irr < 0:
            return False, "INVALID", None, "Irradiance cannot be negative"
        if vol < 0 or cur < 0:
            return False, "INVALID", None, "Voltage and current cannot be negative"

        packet = TelemetryPacket(
            timestamp=ts,
            irradiance=irr,
            voltage=vol,
            current=cur,
            power=pwr,
            temperature=temp,
            mppt_reference_voltage=mppt_ref,
            source=str(data.get("source", "")),
            device_id=str(data.get("device_id", "")),
            sequence_number=int(data.get("sequence_number", 0)),
            received_at=current_time
        )

        quality = "VALID"
        messages = []

        # Stale timestamp (if packet claims to be from >5 minutes ago compared to now)
        # Note: If testing with historical data, this might trigger WARNING. 
        # But we only use TelemetryValidator for LIVE data usually.
        # Actually, let's just check if timestamp went backwards compared to last packet
        if packet.timestamp <= self.last_timestamp and self.last_timestamp != -1.0:
            quality = "WARNING"
            messages.append("Stale or duplicate timestamp")

        if packet.sequence_number <= self.last_sequence_number and packet.sequence_number != 0:
            quality = "WARNING"
            messages.append("Duplicate sequence number")

        # Suspicious zero current/power when irradiance is high
        if irr > 100 and pwr <= 0:
            quality = "WARNING"
            messages.append("Suspicious zero power despite high irradiance")

        self.last_timestamp = packet.timestamp
        if packet.sequence_number != 0:
            self.last_sequence_number = packet.sequence_number
            
        msg = " | ".join(messages) if messages else "OK"
        return True, quality, packet, msg
