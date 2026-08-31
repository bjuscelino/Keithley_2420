from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional, List

try:
    import serial
    import serial.tools.list_ports as list_ports
except Exception:  # pragma: no cover
    serial = None
    list_ports = None


@dataclass
class ConnectionConfig:
    port: str = "AUTO"
    baudrate: int = 19200
    timeout_s: float = 5.0
    terminator: bytes = b"\r"


class Keithley24xxSerial:
    """Comunicação serial RS-232 para Keithley 24xx.

    A classe mantém uma interface semelhante ao modelo documental do Keithley 2100,
    porém usa pyserial e terminador CR, como no código MATLAB original.
    """

    def __init__(self, cfg: Optional[ConnectionConfig] = None):
        self.cfg = cfg or ConnectionConfig()
        self.sp = None
        self.port_used = ""
        self.idn = ""

    @staticmethod
    def list_ports() -> List[str]:
        ports = ["AUTO"]
        if list_ports is None:
            return ports
        try:
            ports.extend([p.device for p in list_ports.comports()])
        except Exception:
            pass
        return ports

    @classmethod
    def auto_find(cls, baudrate: int = 19200, timeout_s: float = 1.5) -> tuple[str, str]:
        for port in cls.list_ports():
            if port == "AUTO":
                continue
            inst = cls(ConnectionConfig(port=port, baudrate=baudrate, timeout_s=timeout_s))
            try:
                inst.connect(open_only=True)
                idn = inst.ask("*IDN?", wait_s=0.25)
                inst.close()
                if idn and ("KEITHLEY" in idn.upper() or "MODEL 24" in idn.upper()):
                    return port, idn
            except Exception:
                inst.close()
        return "", ""

    def connect(self, open_only: bool = False):
        if serial is None:
            raise RuntimeError("pyserial não está instalado. Instale com: pip install pyserial")

        port = str(self.cfg.port).strip()
        preview_idn = ""
        if not port or port.upper() == "AUTO":
            port, preview_idn = self.auto_find(self.cfg.baudrate, min(self.cfg.timeout_s, 1.5))
            if not port:
                raise RuntimeError("Nenhuma Keithley 24xx foi detectada automaticamente.")

        self.close()
        self.sp = serial.Serial(
            port=port,
            baudrate=int(self.cfg.baudrate),
            bytesize=8,
            parity="N",
            stopbits=1,
            timeout=float(self.cfg.timeout_s),
            write_timeout=float(self.cfg.timeout_s),
            xonxoff=False,
            rtscts=False,
            dsrdtr=False,
        )
        self.port_used = port
        try:
            self.sp.reset_input_buffer()
            self.sp.reset_output_buffer()
        except Exception:
            pass
        if not open_only:
            self.idn = preview_idn or self.ask("*IDN?", wait_s=0.30)
            if not self.idn:
                self.safe_off()
                raise RuntimeError(f"A porta {port} abriu, mas não respondeu ao comando *IDN?.")
        return self

    def close(self):
        if self.sp is not None:
            try:
                self.sp.close()
            except Exception:
                pass
        self.sp = None

    def write(self, command: str):
        if self.sp is None:
            raise RuntimeError("Instrumento não conectado.")
        payload = command.encode("ascii", errors="ignore") + self.cfg.terminator
        self.sp.write(payload)

    def read(self, wait_s: float = 0.05) -> str:
        if self.sp is None:
            raise RuntimeError("Instrumento não conectado.")
        time.sleep(wait_s)
        raw = self.sp.read_until(self.cfg.terminator)
        if not raw:
            raw = self.sp.read_until(b"\n")
        return raw.decode("ascii", errors="ignore").strip()

    def ask(self, command: str, wait_s: float = 0.08) -> str:
        self.write(command)
        return self.read(wait_s=wait_s)

    def safe_off(self):
        try:
            self.write(":OUTP OFF")
        except Exception:
            pass
