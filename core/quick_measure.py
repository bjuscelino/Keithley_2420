from __future__ import annotations

import time
from dataclasses import dataclass

from PyQt5.QtCore import QObject, pyqtSignal

from .communication import ConnectionConfig, Keithley24xxSerial
from .measure import MeasureFunctions
from .source import SourceFunctions


@dataclass
class QuickMeasureConfig:
    kind: str
    port: str = "AUTO"
    baudrate: int = 19200
    timeout_s: float = 5.0
    test_voltage_v: float = 0.1
    test_current_ma: float = 0.1
    current_limit_ma: float = 10.0
    voltage_limit_v: float = 20.0
    four_wire: bool = False
    nplc: float = 1.0


class QuickMeasureWorker(QObject):
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, cfg: QuickMeasureConfig):
        super().__init__()
        self.cfg = cfg

    def run(self):
        instrument = None
        try:
            instrument = Keithley24xxSerial(ConnectionConfig(
                self.cfg.port, self.cfg.baudrate, self.cfg.timeout_s
            )).connect()
            instrument.write("*RST")
            time.sleep(0.2)
            instrument.write(":SYST:REM")
            source = SourceFunctions(instrument)
            measure = MeasureFunctions(instrument)

            if self.cfg.kind in ("resistance", "voltage"):
                current_a = self.cfg.test_current_ma / 1000.0 if self.cfg.kind == "resistance" else 0.0
                source.current(current_a, self.cfg.voltage_limit_v)
                instrument.write(':SENS:FUNC "VOLT"')
            else:
                source.voltage(0.0, self.cfg.current_limit_ma / 1000.0)
                instrument.write(':SENS:FUNC "CURR"')
            measure.configure(self.cfg.four_wire, self.cfg.nplc)

            source.on()
            time.sleep(0.15)
            voltage_v, current_a, raw = measure.read_voltage_current()
            result = {
                "kind": self.cfg.kind,
                "voltage_v": voltage_v,
                "current_a": current_a,
                "current_ma": current_a * 1000.0,
                "resistance_ohm": measure.resistance(voltage_v, current_a),
                "four_wire": self.cfg.four_wire,
                "raw": raw,
            }
            source.off()
            self.finished.emit(result)
        except Exception as exc:
            if instrument is not None:
                instrument.safe_off()
            self.error.emit(str(exc))
        finally:
            if instrument is not None:
                instrument.close()
