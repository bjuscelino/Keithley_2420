from __future__ import annotations

import math
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Any, List

from PyQt5.QtCore import QObject, pyqtSignal

from .communication import Keithley24xxSerial, ConnectionConfig
from .save_data import save_rows, IncrementalDataWriter
from .measure import MeasureFunctions
from .source import SourceFunctions


@dataclass
class AcquisitionConfig:
    mode: str
    port: str = "AUTO"
    baudrate: int = 19200
    timeout_s: float = 5.0
    wire: str = "2 fios"
    save_folder: str = ""
    file_base: str = "KEITHLEY"
    file_format: str = "TXT"
    save_enabled: bool = True
    v_start: float = -3.0
    v_end: float = 3.0
    v_step: float = 0.1
    point_delay_s: float = 0.5
    v_fixed: float = -3.0
    v_read: float = 0.1
    v_a: float = -3.0
    v_b: float = 3.0
    hold_s: float = 10.0
    sample_rate_hz: float = 2.0
    current_fixed_ma: float = 1.0
    current_compliance_ma: float = 300.0
    voltage_compliance_v: float = 20.0
    min_current_ma: float = 0.001
    cycles: int = 1
    nplc: float = 1.0
    autorange: bool = True
    four_point_factor: float = 1.0


class AcquisitionWorker(QObject):
    status = pyqtSignal(str)
    point = pyqtSignal(dict)
    finished = pyqtSignal(str, str)
    error = pyqtSignal(str)

    def __init__(self, cfg: AcquisitionConfig):
        super().__init__()
        self.cfg = cfg
        self.stop_requested = False
        self.rows: List[Dict[str, Any]] = []
        self.inst = None
        self.source = None
        self.measure = None
        self.saver = None
        self.saved_path = ""

    def request_stop(self):
        self.stop_requested = True

    def run(self):
        try:
            self.inst = Keithley24xxSerial(ConnectionConfig(self.cfg.port, self.cfg.baudrate, self.cfg.timeout_s)).connect()
            self.source = SourceFunctions(self.inst)
            self.measure = MeasureFunctions(self.inst)
            self._configure_common()
            t0 = time.time()
            self.rows = []
            self._open_incremental_saver()

            mode = self.cfg.mode
            if mode == "ivr":
                self._run_ivr(t0, continuous=True)
            elif mode == "cycle_iv":
                self._run_ivr(t0, continuous=False)
            elif mode == "v_const":
                self._run_voltage_constant(t0)
            elif mode == "v_alt":
                self._run_voltage_alternation(t0)
            elif mode == "i_const":
                self._run_current_constant(t0)
            elif mode == "rxt":
                self._run_rxt(t0)
            else:
                raise RuntimeError(f"Modo desconhecido: {mode}")

            self._safe_off_close()
            self._close_incremental_saver()
            self.finished.emit("Aquisição finalizada.", self.saved_path)
        except Exception as exc:
            self._safe_off_close()
            self._close_incremental_saver()
            self.error.emit(str(exc))
            self.finished.emit("Aquisição interrompida por erro.", self.saved_path)

    def _configure_common(self):
        i_limit = max(abs(self.cfg.current_compliance_ma) / 1000.0, 1e-9)
        v_limit = max(abs(self.cfg.voltage_compliance_v), 1e-9)
        self.inst.write("*RST")
        time.sleep(0.20)
        self.inst.write(":SYST:REM")
        if self.cfg.mode == "i_const":
            self.source.current(0.0, v_limit)
            self.inst.write(':SENS:FUNC "VOLT"')
        else:
            self.source.voltage(0.0, i_limit)
            self.inst.write(':SENS:FUNC "CURR"')
            if self.cfg.autorange:
                self.inst.write(":SENS:CURR:RANG:AUTO ON")
        self.measure.configure("4" in self.cfg.wire, self.cfg.nplc)
        self.status.emit("Configuração enviada; saída do instrumento ligada (:OUTP ON).")
        self.source.on()
        time.sleep(0.15)

    def _read_voltage_current(self) -> tuple[float, float, str]:
        self.status.emit("Lendo resposta do instrumento (:READ?).")
        return self.measure.read_voltage_current()

    def _set_voltage(self, v: float):
        self.status.emit(f"Aplicando tensão: {v:.6g} V")
        self.source.set_voltage(v)
        time.sleep(0.05)

    def _set_current(self, i_a: float):
        self.status.emit(f"Aplicando corrente: {i_a*1000.0:.6g} mA")
        self.source.set_current(i_a)
        time.sleep(0.05)

    def _append_voltage_row(self, t0: float, v: float, phase: str):
        measured_v, i_a, raw = self._read_voltage_current()
        im_a = i_a * 1000.0 if math.isfinite(i_a) else math.nan
        r = math.nan
        if math.isfinite(measured_v) and math.isfinite(i_a) and abs(im_a) >= self.cfg.min_current_ma:
            r = measured_v / i_a
        row = {
            "Tempo_s": round(time.time() - t0, 6),
            "Amostra": len(self.rows) + 1,
            "Fase": phase,
            "Tensao_V": measured_v,
            "Tensao_programada_V": v,
            "Corrente_A": i_a,
            "Corrente_mA": im_a,
            "Resistencia_ohm": r,
            "Fator_correcao_4_pontas": self.cfg.four_point_factor,
            "Resistencia_corrigida_ohm": self._correct_resistance(r),
            "Resposta_bruta": raw,
        }
        self.rows.append(row)
        self._write_incremental_row(row)
        self.point.emit(row)
        return row

    def _append_current_row(self, t0: float, i_a: float, phase: str):
        v, measured_i_a, raw = self._read_voltage_current()
        r = math.nan
        if math.isfinite(v) and math.isfinite(measured_i_a) and abs(measured_i_a) > 1e-15:
            r = v / measured_i_a
        row = {
            "Tempo_s": round(time.time() - t0, 6),
            "Amostra": len(self.rows) + 1,
            "Fase": phase,
            "Tensao_V": v,
            "Corrente_A": measured_i_a,
            "Corrente_mA": measured_i_a * 1000.0,
            "Corrente_programada_A": i_a,
            "Resistencia_ohm": r,
            "Fator_correcao_4_pontas": self.cfg.four_point_factor,
            "Resistencia_corrigida_ohm": self._correct_resistance(r),
            "Resposta_bruta": raw,
        }
        self.rows.append(row)
        self._write_incremental_row(row)
        self.point.emit(row)
        return row


    def _correct_resistance(self, resistance: float) -> float:
        if math.isfinite(resistance) and "4" in str(self.cfg.wire):
            return resistance * max(float(self.cfg.four_point_factor), 0.0)
        return resistance

    def _sweep_values(self):
        v1, v2, step = self.cfg.v_start, self.cfg.v_end, abs(self.cfg.v_step)
        if step <= 0:
            raise RuntimeError("O passo de tensão deve ser positivo.")
        if v1 == v2:
            return [v1]
        direction = 1.0 if v2 > v1 else -1.0
        vals = []
        v = v1
        while (direction > 0 and v <= v2 + 1e-12) or (direction < 0 and v >= v2 - 1e-12):
            vals.append(float(v))
            v += direction * step
        if abs(vals[-1] - v2) > 1e-12:
            vals.append(float(v2))
        return vals

    def _run_ivr(self, t0: float, continuous: bool):
        max_cycles = 10**9 if continuous and self.cfg.cycles <= 0 else max(self.cfg.cycles, 1)
        base = self._sweep_values()
        for cyc in range(1, max_cycles + 1):
            for phase, seq in [(f"Ciclo_{cyc}_ida", base), (f"Ciclo_{cyc}_volta", list(reversed(base))[:])]:
                for v in seq:
                    if self.stop_requested:
                        return
                    self._set_voltage(v)
                    time.sleep(max(self.cfg.point_delay_s, 0.0))
                    row = self._append_voltage_row(t0, v, phase)
                    self.status.emit(f"IVR | {phase} | V={row['Tensao_V']:.6g} V | I={row['Corrente_mA']:.6g} mA")
            if continuous and self.cfg.cycles <= 0:
                continue

    def _run_voltage_constant(self, t0: float):
        interval = 1.0 / max(self.cfg.sample_rate_hz, 1e-9)
        self._set_voltage(self.cfg.v_fixed)
        while not self.stop_requested:
            loop = time.time()
            row = self._append_voltage_row(t0, self.cfg.v_fixed, "Tensao_constante")
            self.status.emit(f"Tensão constante | V={row['Tensao_V']:.6g} V | I={row['Corrente_mA']:.6g} mA | R={row['Resistencia_ohm']:.6g} Ω")
            self._wait_remaining(loop, interval)

    def _run_rxt(self, t0: float):
        interval = 1.0 / max(self.cfg.sample_rate_hz, 1e-9)
        self._set_voltage(self.cfg.v_read)
        while not self.stop_requested:
            loop = time.time()
            row = self._append_voltage_row(t0, self.cfg.v_read, "Rxt")
            self.status.emit(f"R×T | V leitura={self.cfg.v_read:.6g} V | R={row['Resistencia_ohm']:.6g} Ω")
            self._wait_remaining(loop, interval)

    def _run_voltage_alternation(self, t0: float):
        interval = 1.0 / max(self.cfg.sample_rate_hz, 1e-9)
        block = 0
        while not self.stop_requested:
            block += 1
            for label, v in [("V1", self.cfg.v_a), ("V2", self.cfg.v_b)]:
                self._set_voltage(v)
                end_at = time.time() + max(self.cfg.hold_s, 0.0)
                while time.time() < end_at and not self.stop_requested:
                    loop = time.time()
                    row = self._append_voltage_row(t0, v, f"Bloco_{block}_{label}")
                    self.status.emit(f"Alternância | {label}={v:.6g} V | I={row['Corrente_mA']:.6g} mA")
                    self._wait_remaining(loop, interval)

    def _run_current_constant(self, t0: float):
        interval = 1.0 / max(self.cfg.sample_rate_hz, 1e-9)
        i_a = self.cfg.current_fixed_ma / 1000.0
        self._set_current(i_a)
        while not self.stop_requested:
            loop = time.time()
            row = self._append_current_row(t0, i_a, "Corrente_constante")
            self.status.emit(f"Corrente constante | I={self.cfg.current_fixed_ma:.6g} mA | V={row['Tensao_V']:.6g} V | R={row['Resistencia_ohm']:.6g} Ω")
            self._wait_remaining(loop, interval)

    def _wait_remaining(self, start: float, interval: float):
        remaining = interval - (time.time() - start)
        while remaining > 0 and not self.stop_requested:
            time.sleep(min(0.05, remaining))
            remaining = interval - (time.time() - start)

    def _safe_off_close(self):
        if self.inst is not None:
            self.status.emit("Desligando saída do instrumento (:OUTP OFF).")
            self.inst.safe_off()
            self.inst.close()
            self.inst = None

    def _build_save_path(self, suffix: str = "") -> Path:
        folder = Path(self.cfg.save_folder or Path.home())
        ext = "csv" if self.cfg.file_format.upper() == "CSV" else "txt"
        ts = time.strftime("%Y-%m-%d_%H-%M-%S")
        return folder / f"{self.cfg.file_base}_{self.cfg.mode}_{ts}{suffix}.{ext}"

    def _metadata(self) -> Dict[str, Any]:
        metadata = asdict(self.cfg)
        if self.inst:
            metadata["IDN"] = self.inst.idn
            metadata["Porta_usada"] = self.inst.port_used
        metadata["Salvamento"] = "incremental_ponto_a_ponto"
        return metadata

    def _open_incremental_saver(self):
        if not self.cfg.save_enabled:
            return
        path = self._build_save_path()
        self.saver = IncrementalDataWriter(path, self._metadata(), self.cfg.file_format).open()
        self.saved_path = str(path)
        self.status.emit(f"Arquivo criado para salvamento ponto a ponto: {self.saved_path}")

    def _write_incremental_row(self, row: Dict[str, Any]):
        if self.saver is not None:
            self.saver.write_row(row)

    def _close_incremental_saver(self):
        if self.saver is not None:
            self.saver.close()
            self.saver = None

    def _save_if_needed(self, suffix: str = "") -> str:
        if not self.cfg.save_enabled or not self.rows:
            return ""
        path = self._build_save_path(suffix)
        metadata = self._metadata()
        save_rows(path, metadata, self.rows, self.cfg.file_format)
        return str(path)
