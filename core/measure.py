from __future__ import annotations

import math


class MeasureFunctions:
    """Configuração e leitura das grandezas medidas pelo Keithley."""

    def __init__(self, instrument):
        self.instrument = instrument

    def configure(self, four_wire: bool = False, nplc: float = 1.0):
        self.instrument.write(":SYST:RSEN ON" if four_wire else ":SYST:RSEN OFF")
        self.instrument.write(f":SENS:NPLC {max(nplc, 0.01):.12g}")
        self.instrument.write(":FORM:ELEM VOLT,CURR")
        self.instrument.write(":TRIG:COUN 1")

    def read_voltage_current(self) -> tuple[float, float, str]:
        raw = self.instrument.ask(":READ?", wait_s=0.08)
        values = []
        for part in raw.replace(";", ",").split(","):
            try:
                values.append(float(part.strip()))
            except ValueError:
                pass
        voltage = values[0] if len(values) > 0 else math.nan
        current = values[1] if len(values) > 1 else math.nan
        return voltage, current, raw

    @staticmethod
    def resistance(voltage_v: float, current_a: float) -> float:
        if math.isfinite(voltage_v) and math.isfinite(current_a) and abs(current_a) > 1e-15:
            return voltage_v / current_a
        return math.nan
