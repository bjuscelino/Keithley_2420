from __future__ import annotations


class SourceFunctions:
    """Comandos SCPI relacionados somente à fonte do Keithley."""

    def __init__(self, instrument):
        self.instrument = instrument

    def voltage(self, value_v: float, current_limit_a: float):
        self.instrument.write(":SOUR:FUNC VOLT")
        self.instrument.write(":SOUR:VOLT:MODE FIX")
        self.instrument.write(f":SENS:CURR:PROT {max(abs(current_limit_a), 1e-9):.12g}")
        self.set_voltage(value_v)

    def current(self, value_a: float, voltage_limit_v: float):
        self.instrument.write(":SOUR:FUNC CURR")
        self.instrument.write(":SOUR:CURR:MODE FIX")
        self.instrument.write(f":SENS:VOLT:PROT {max(abs(voltage_limit_v), 1e-9):.12g}")
        self.set_current(value_a)

    def set_voltage(self, value_v: float):
        self.instrument.write(f":SOUR:VOLT:LEV {value_v:.12g}")

    def set_current(self, value_a: float):
        self.instrument.write(f":SOUR:CURR:LEV {value_a:.12g}")

    def on(self):
        self.instrument.write(":OUTP ON")

    def off(self):
        self.instrument.safe_off()
