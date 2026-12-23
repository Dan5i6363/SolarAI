from abc import ABC, abstractmethod
from typing import Optional, Tuple
from hardware.schema import TelemetryPacket, TelemetryValidator

class TelemetryAdapter(ABC):
    def __init__(self):
        self.validator = TelemetryValidator()
        self.connected = False
        self.connection_error = ""
        self.packets_received = 0
        self.last_quality = "NOT CONFIGURED"
        self.last_update = 0.0

    @abstractmethod
    def connect(self) -> bool:
        pass

    @abstractmethod
    def disconnect(self) -> None:
        pass

    @abstractmethod
    def read_raw(self) -> Optional[str]:
        """Read a raw string payload from the hardware."""
        pass
        
    def read(self) -> Tuple[bool, str, Optional[TelemetryPacket], str]:
        """
        Read from hardware and validate. 
        Returns (is_valid, quality, packet, msg)
        """
        if not self.connected:
            return False, "DISCONNECTED", None, self.connection_error or "Not connected"
            
        raw = self.read_raw()
        if not raw:
            return False, "DISCONNECTED" if not self.connected else "WARNING", None, "No data available"
            
        is_valid, quality, packet, msg = self.validator.validate(raw)
        if is_valid:
            self.packets_received += 1
            self.last_quality = quality
            self.last_update = packet.received_at
            
        return is_valid, quality, packet, msg

class MockHardwareAdapter(TelemetryAdapter):
    """A mock adapter that yields valid packets for testing."""
    def __init__(self, payloads=None):
        super().__init__()
        self.payloads = payloads or []
        self.index = 0
        
    def connect(self) -> bool:
        self.connected = True
        return True
        
    def disconnect(self) -> None:
        self.connected = False
        
    def read_raw(self) -> Optional[str]:
        if not self.connected:
            return None
        if self.index < len(self.payloads):
            val = self.payloads[self.index]
            self.index += 1
            return val
        return None

class SerialTelemetryAdapter(TelemetryAdapter):
    """Adapter for reading newline-delimited telemetry over serial."""
    def __init__(self, port: str, baudrate: int = 115200, timeout: float = 2.0):
        super().__init__()
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.connection = None

    def connect(self) -> bool:
        if not self.port:
            self.connection_error = "Port not configured"
            return False
        try:
            import serial
            self.connection = serial.Serial(self.port, self.baudrate, timeout=self.timeout)
            self.connected = True
            self.connection_error = ""
            return True
        except Exception as e:
            self.connected = False
            self.connection_error = str(e)
            return False

    def disconnect(self) -> None:
        self.connected = False
        if self.connection:
            try:
                self.connection.close()
            except Exception:
                pass
            self.connection = None

    def read_raw(self) -> Optional[str]:
        if not self.connected or not self.connection:
            return None
        try:
            # Note: in a Streamlit context, blocking serial reads are dangerous.
            # Timeout should be small, and we shouldn't block indefinitely.
            if self.connection.in_waiting > 0:
                line = self.connection.readline()
                return line.decode('utf-8', errors='replace').strip()
            return None
        except Exception as e:
            self.disconnect()
            self.connection_error = f"Read error: {e}"
            return None
