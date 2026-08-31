from __future__ import annotations

import csv
import os
from datetime import datetime
from pathlib import Path
from typing import Iterable, Mapping, Any


def default_data_dir(module_name: str | None = None) -> Path:
    """Pasta padrão de saída.

    Por padrão, os dados são salvos em Documents/KEITHLEY_OTA.
    Quando um módulo é informado, cria-se uma subpasta curta para separar
    automaticamente IVR, tensão constante, alternância, corrente constante,
    R x T e ciclagem IV.
    """
    base = Path.home() / "Documents" / "KEITHLEY_OTA"
    if module_name:
        return base / sanitize_filename_base(module_name, "Modulo")
    return base


def sanitize_filename_base(name: str, default: str = "KEITHLEY") -> str:
    import re
    base = (name or default).strip()
    base = re.sub(r"[^a-zA-Z0-9_\-]", "_", base)
    base = re.sub(r"_+", "_", base).strip("_")
    return base or default


class IncrementalDataWriter:
    """Cria o arquivo no início da aquisição e grava cada ponto imediatamente.

    Essa estratégia reduz risco de perda de dados quando há queda de energia,
    travamento da interface ou interrupção inesperada da medição.
    """

    def __init__(self, path: str | Path, metadata: Mapping[str, Any], fmt: str = "TXT"):
        self.path = Path(path)
        self.metadata = dict(metadata)
        self.fmt = fmt.upper()
        self.file = None
        self.writer = None
        self.columns = None

    def open(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        newline = "" if self.fmt == "CSV" else None
        self.file = self.path.open("w", newline=newline, encoding="utf-8")
        if self.fmt != "CSV":
            self.file.write("# KEITHLEY Organic Thin-Film Analyzer\n")
            self.file.write(f"# Data_hora_inicio: {datetime.now().isoformat(timespec='seconds')}\n")
        for key, value in self.metadata.items():
            self.file.write(f"# {key}: {value}\n")
        if self.fmt != "CSV":
            self.file.write("\n")
        self._flush()
        return self

    def write_row(self, row: Mapping[str, Any]):
        if self.file is None:
            self.open()
        if self.columns is None:
            self.columns = list(row.keys())
            if self.fmt == "CSV":
                self.writer = csv.DictWriter(self.file, fieldnames=self.columns)
                self.writer.writeheader()
            else:
                self.file.write("\t".join(self.columns) + "\n")
        if self.fmt == "CSV":
            self.writer.writerow({col: row.get(col, "") for col in self.columns})
        else:
            self.file.write("\t".join(str(row.get(col, "")) for col in self.columns) + "\n")
        self._flush()

    def _flush(self):
        if self.file is not None:
            self.file.flush()
            try:
                os.fsync(self.file.fileno())
            except Exception:
                pass

    def close(self):
        if self.file is not None:
            try:
                self.file.write(f"# Data_hora_fim: {datetime.now().isoformat(timespec='seconds')}\n") if self.fmt != "CSV" else None
                self._flush()
                self.file.close()
            except Exception:
                pass
        self.file = None


def save_rows(path: str | Path, metadata: Mapping[str, Any], rows: Iterable[Mapping[str, Any]], fmt: str = "TXT") -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = list(rows)
    columns = list(rows[0].keys()) if rows else ["Tempo_s", "Amostra", "Tensao_V", "Corrente_A", "Resistencia_ohm", "Fase"]

    if fmt.upper() == "CSV":
        with path.open("w", newline="", encoding="utf-8") as f:
            for key, value in metadata.items():
                f.write(f"# {key}: {value}\n")
            writer = csv.DictWriter(f, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
    else:
        with path.open("w", encoding="utf-8") as f:
            f.write("# KEITHLEY Organic Thin-Film Analyzer\n")
            f.write(f"# Data_hora_salvamento: {datetime.now().isoformat(timespec='seconds')}\n")
            for key, value in metadata.items():
                f.write(f"# {key}: {value}\n")
            f.write("\n")
            f.write("\t".join(columns) + "\n")
            for row in rows:
                f.write("\t".join(str(row.get(col, "")) for col in columns) + "\n")
    return path
