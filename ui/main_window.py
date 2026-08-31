from __future__ import annotations

from datetime import datetime
from typing import Dict, List

import matplotlib
matplotlib.use("Qt5Agg")
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from PyQt5.QtCore import Qt, QThread
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QComboBox, QDoubleSpinBox, QSpinBox, QLineEdit, QCheckBox, QFileDialog,
    QGroupBox, QTabWidget, QMessageBox, QPlainTextEdit, QFrame, QProgressBar,
    QScrollArea, QSplitter, QSizePolicy, QDialog, QDialogButtonBox, QApplication,
    QTableWidget, QTableWidgetItem, QHeaderView
)

from core.acquisition import AcquisitionConfig, AcquisitionWorker
from core.communication import Keithley24xxSerial
from core.modes import MODES
from core.quick_measure import QuickMeasureConfig, QuickMeasureWorker
from core.save_data import default_data_dir, sanitize_filename_base
from ui.theme import stylesheet


class PlotCanvas(FigureCanvas):
    def __init__(self, plot_defs):
        self.figure = Figure(figsize=(7, 5.5), dpi=100)
        super().__init__(self.figure)
        self._plot_defs = list(plot_defs)
        # Um gráfico por padrão; os demais são escolhidos quando necessários.
        self.selected_indices = [0] if self._plot_defs else []
        self.custom_labels = {i: {"title": t, "xlabel": x, "ylabel": y} for i, (t, x, y) in enumerate(self._plot_defs)}
        self.axes = []
        self.rebuild_axes()

    def visible_plot_indices(self):
        return list(self.selected_indices) or ([0] if self._plot_defs else [])

    def set_selected_plot(self, index: int):
        if index < 0:
            self.selected_indices = list(range(len(self._plot_defs)))
        else:
            self.selected_indices = [index]
        self.rebuild_axes()

    def set_selected_plots(self, indices: List[int]):
        valid = [i for i in indices if 0 <= i < len(self._plot_defs)]
        self.selected_indices = valid or ([0] if self._plot_defs else [])
        self.rebuild_axes()

    def set_custom_labels(self, index: int, title: str, xlabel: str, ylabel: str):
        if 0 <= index < len(self._plot_defs):
            default_title, default_x, default_y = self._plot_defs[index]
            self.custom_labels[index] = {
                "title": title.strip() or default_title,
                "xlabel": xlabel.strip() or default_x,
                "ylabel": ylabel.strip() or default_y,
            }
            self.rebuild_axes()

    def rebuild_axes(self):
        self.figure.clear()
        self.axes = []
        indices = self.visible_plot_indices()
        for pos, idx in enumerate(indices, start=1):
            labels = self.custom_labels[idx]
            ax = self.figure.add_subplot(len(indices), 1, pos)
            ax.set_title(labels["title"])
            ax.set_xlabel(labels["xlabel"])
            ax.set_ylabel(labels["ylabel"])
            ax.grid(True)
            ax._keithler_plot_index = idx
            self.axes.append(ax)
        self.figure.tight_layout(pad=2.0)
        self.draw_idle()

    def reset(self):
        for ax in self.axes:
            idx = ax._keithler_plot_index
            labels = self.custom_labels[idx]
            ax.clear()
            ax.set_title(labels["title"])
            ax.set_xlabel(labels["xlabel"])
            ax.set_ylabel(labels["ylabel"])
            ax.grid(True)
        self.draw_idle()


class PlotSelectionDialog(QDialog):
    def __init__(self, plot_defs, selected_indices, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Selecionar gráficos")
        self.setMinimumWidth(360)
        layout = QVBoxLayout(self)
        info = QLabel("Selecione quais gráficos devem ficar visíveis nesta aba.")
        info.setWordWrap(True)
        layout.addWidget(info)
        self.checks = []
        selected = set(selected_indices)
        for idx, (title, xlabel, ylabel) in enumerate(plot_defs):
            cb = QCheckBox(f"{title}  |  X: {xlabel}  |  Y: {ylabel}")
            cb.setChecked(idx in selected)
            layout.addWidget(cb)
            self.checks.append((idx, cb))
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def selected(self):
        return [idx for idx, cb in self.checks if cb.isChecked()]


class ModeTab(QWidget):
    def __init__(self, mode_key: str, parent_window: "MainWindow"):
        super().__init__()
        self.mode_key = mode_key
        self.window = parent_window
        self.rows: List[dict] = []
        self.thread = None
        self.worker = None
        self._build_ui()

    def _build_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        splitter = QSplitter(Qt.Horizontal)
        root.addWidget(splitter)

        left_panel = QWidget()
        left_panel.setMinimumWidth(310)
        left_panel.setMaximumWidth(480)
        left_panel_layout = QVBoxLayout(left_panel)
        left_panel_layout.setContentsMargins(0, 0, 0, 0)
        left_panel_layout.setSpacing(6)

        left_container = QWidget()
        left = QVBoxLayout(left_container)
        left.setContentsMargins(6, 6, 6, 6)
        left.setSpacing(8)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidget(left_container)
        left_panel_layout.addWidget(scroll, 1)
        splitter.addWidget(left_panel)

        desc = QLabel(MODES[self.mode_key]["description"])
        desc.setWordWrap(True)
        left.addWidget(desc)

        self.params_box = QGroupBox("Parâmetros")
        grid = QGridLayout(self.params_box)
        left.addWidget(self.params_box)
        r = 0

        self.fields: Dict[str, QWidget] = {}
        def add_spin(name, label, value, minimum=-1e9, maximum=1e9, decimals=6):
            nonlocal r
            grid.addWidget(QLabel(label), r, 0)
            w = QDoubleSpinBox()
            w.setRange(minimum, maximum)
            w.setDecimals(decimals)
            w.setValue(value)
            grid.addWidget(w, r, 1)
            self.fields[name] = w
            r += 1

        def add_int(name, label, value, minimum=0, maximum=1000000):
            nonlocal r
            grid.addWidget(QLabel(label), r, 0)
            w = QSpinBox()
            w.setRange(minimum, maximum)
            w.setValue(value)
            grid.addWidget(w, r, 1)
            self.fields[name] = w
            r += 1

        if self.mode_key in ("ivr", "cycle_iv"):
            add_spin("v_start", "Tensão inicial (V):", -3.0)
            add_spin("v_end", "Tensão final (V):", 3.0)
            add_spin("v_step", "Passo (V):", 0.1, minimum=1e-9)
            add_spin("point_delay_s", "Tempo por ponto (s):", 0.5, minimum=0.0, decimals=3)
            add_int("cycles", "Ciclos (0 = contínuo):" if self.mode_key == "ivr" else "Número de ciclos:", 0 if self.mode_key == "ivr" else 3, minimum=0)
        elif self.mode_key == "v_const":
            add_spin("v_fixed", "Tensão fixa (V):", -3.0)
            add_spin("sample_rate_hz", "Medições por segundo:", 2.0, minimum=0.0001, decimals=3)
        elif self.mode_key == "v_alt":
            add_spin("v_a", "Tensão V1 (V):", -3.0)
            add_spin("v_b", "Tensão V2 (V):", 3.0)
            add_spin("hold_s", "Tempo por tensão (s):", 10.0, minimum=0.001, decimals=3)
            add_spin("sample_rate_hz", "Medições por segundo:", 2.0, minimum=0.0001, decimals=3)
        elif self.mode_key == "i_const":
            add_spin("current_fixed_ma", "Corrente fixa (mA):", 1.0)
            add_spin("voltage_compliance_v", "Compliance de tensão (V):", 20.0, minimum=0.001)
            add_spin("sample_rate_hz", "Medições por segundo:", 2.0, minimum=0.0001, decimals=3)
        elif self.mode_key == "rxt":
            add_spin("v_read", "Tensão de leitura (V):", 0.1)
            add_spin("sample_rate_hz", "Medições por segundo:", 2.0, minimum=0.0001, decimals=3)

        add_spin("current_compliance_ma", "Compliance de corrente (mA):", 300.0, minimum=0.000001, decimals=6)
        add_spin("min_current_ma", "Corrente mínima p/ R (mA):", 0.001, minimum=0.0, decimals=6)
        add_spin("nplc", "NPLC:", 1.0, minimum=0.01, maximum=10.0, decimals=3)

        grid.addWidget(QLabel("Ligação:"), r, 0)
        self.wire = QComboBox()
        self.wire.addItems(["2 fios", "4 fios"])
        grid.addWidget(self.wire, r, 1)
        r += 1

        add_spin("four_point_factor", "Fator correção 4 pontas:", 1.0, minimum=0.0, maximum=1e9, decimals=6)

        self.autorange = QCheckBox("Autorange de corrente")
        self.autorange.setChecked(True)
        grid.addWidget(self.autorange, r, 0, 1, 2)

        save_box = QGroupBox("Salvamento dos dados")
        save_grid = QGridLayout(save_box)
        left.addWidget(save_box)
        self.save_enabled = QCheckBox("Salvar dados desta aquisição")
        self.save_enabled.setChecked(True)
        save_grid.addWidget(self.save_enabled, 0, 0, 1, 3)
        self.folder = QLineEdit(str(default_data_dir(MODES[self.mode_key]["folder"])))
        btn_folder = QPushButton("Escolher…")
        btn_folder.clicked.connect(self.select_folder)
        save_grid.addWidget(QLabel("Pasta:"), 1, 0)
        save_grid.addWidget(self.folder, 1, 1)
        save_grid.addWidget(btn_folder, 1, 2)
        self.file_base = QLineEdit(MODES[self.mode_key]["folder"])
        self.file_base.setPlaceholderText("Ex.: amostra_01")
        self.file_format = QComboBox()
        self.file_format.addItems(["TXT", "CSV"])
        save_grid.addWidget(QLabel("Nome do arquivo:"), 2, 0)
        save_grid.addWidget(self.file_base, 2, 1, 1, 2)
        save_grid.addWidget(QLabel("Formato:"), 3, 0)
        save_grid.addWidget(self.file_format, 3, 1)
        save_hint = QLabel("Data, hora e modo são adicionados automaticamente ao nome.")
        save_hint.setObjectName("Hint")
        save_hint.setWordWrap(True)
        save_grid.addWidget(save_hint, 4, 0, 1, 3)
        self.save_widgets = [self.folder, btn_folder, self.file_base, self.file_format]
        self.save_enabled.toggled.connect(self._toggle_save_fields)

        plot_box = QGroupBox("Gráfico")
        plot_grid = QGridLayout(plot_box)
        left.addWidget(plot_box)
        self.canvas = PlotCanvas(MODES[self.mode_key]["plots"])
        self.plot_selector = QComboBox()
        self.plot_selector.addItem("Escolher gráficos...", -2)
        for idx, (title, _, _) in enumerate(MODES[self.mode_key]["plots"]):
            self.plot_selector.addItem(title, idx)
        self.plot_selector.addItem("Todos os gráficos", -1)
        self.plot_selector.setCurrentIndex(self.plot_selector.findData(0))
        self.plot_selector.currentIndexChanged.connect(self.change_visible_plot)
        self.plot_title = QLineEdit()
        self.plot_x = QLineEdit()
        self.plot_y = QLineEdit()
        btn_apply_labels = QPushButton("Aplicar nomes")
        btn_apply_labels.clicked.connect(self.apply_axis_labels)
        plot_grid.addWidget(QLabel("Exibir:"), 0, 0)
        plot_grid.addWidget(self.plot_selector, 0, 1, 1, 2)
        plot_grid.addWidget(QLabel("Título:"), 1, 0)
        plot_grid.addWidget(self.plot_title, 1, 1, 1, 2)
        plot_grid.addWidget(QLabel("Eixo X:"), 2, 0)
        plot_grid.addWidget(self.plot_x, 2, 1, 1, 2)
        plot_grid.addWidget(QLabel("Eixo Y:"), 3, 0)
        plot_grid.addWidget(self.plot_y, 3, 1, 1, 2)
        plot_grid.addWidget(btn_apply_labels, 4, 1)
        self.load_plot_label_fields()

        controls = QFrame()
        controls.setObjectName("AcquisitionControls")
        controls_layout = QVBoxLayout(controls)
        controls_layout.setContentsMargins(8, 8, 8, 8)
        controls_layout.setSpacing(6)
        btns = QHBoxLayout()
        controls_layout.addLayout(btns)
        self.btn_start = QPushButton("Iniciar")
        self.btn_start.setObjectName("Primary")
        self.btn_stop = QPushButton("Parar")
        self.btn_stop.setObjectName("Stop")
        btns.addWidget(self.btn_start)
        btns.addWidget(self.btn_stop)

        self.progress = QProgressBar()
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        self.progress.setTextVisible(True)
        self.progress.setFormat("Aguardando")
        controls_layout.addWidget(self.progress)

        self.local_status = QLabel("Resultado: aguardando aquisição.")
        self.local_status.setObjectName("LocalStatus")
        self.local_status.setWordWrap(True)
        controls_layout.addWidget(self.local_status)
        left_panel_layout.addWidget(controls, 0)

        self.btn_start.clicked.connect(self.start)
        self.btn_stop.clicked.connect(self.stop)

        left.addStretch(1)

        right_container = QWidget()
        right = QVBoxLayout(right_container)
        right.setContentsMargins(6, 6, 6, 6)
        right.setSpacing(6)
        splitter.addWidget(right_container)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([360, 950])
        right.addWidget(self.canvas, 1)
        log_bar = QHBoxLayout()
        self.btn_toggle_log = QPushButton("Mostrar log")
        self.btn_toggle_log.setCheckable(True)
        self.btn_toggle_log.clicked.connect(self.toggle_log)
        log_bar.addStretch(1)
        log_bar.addWidget(self.btn_toggle_log)
        right.addLayout(log_bar)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(120)
        self.log.setVisible(False)
        right.addWidget(self.log)

    def toggle_log(self):
        visible = self.btn_toggle_log.isChecked()
        self.log.setVisible(visible)
        self.btn_toggle_log.setText("Ocultar log" if visible else "Mostrar log")

    def _toggle_save_fields(self, enabled: bool):
        for widget in self.save_widgets:
            widget.setEnabled(enabled)

    def set_local_status(self, text: str):
        self.local_status.setText(f"Resultado: {text}")
        if self.thread is not None:
            self.progress.setRange(0, 0)
            self.progress.setFormat(text[:80])
        else:
            self.progress.setRange(0, 1)
            self.progress.setValue(0)
            self.progress.setFormat("Aguardando")

    def select_folder(self):
        chosen = QFileDialog.getExistingDirectory(self, "Selecionar pasta", self.folder.text())
        if chosen:
            self.folder.setText(chosen)

    def load_plot_label_fields(self):
        idx = self.plot_selector.currentData() if hasattr(self, "plot_selector") else -1
        if idx is None or idx < 0:
            idx = self.canvas.visible_plot_indices()[0] if self.canvas.visible_plot_indices() else 0
        labels = self.canvas.custom_labels[idx]
        self.plot_title.setText(labels["title"])
        self.plot_x.setText(labels["xlabel"])
        self.plot_y.setText(labels["ylabel"])

    def change_visible_plot(self):
        idx = self.plot_selector.currentData()
        if idx == -2:
            dialog = PlotSelectionDialog(MODES[self.mode_key]["plots"], self.canvas.visible_plot_indices(), self)
            if dialog.exec_() == QDialog.Accepted:
                selected = dialog.selected()
                self.canvas.set_selected_plots(selected)
                visible = self.canvas.visible_plot_indices()
                self.plot_selector.blockSignals(True)
                if len(visible) == 1:
                    self.plot_selector.setCurrentIndex(self.plot_selector.findData(visible[0]))
                elif len(visible) == len(MODES[self.mode_key]["plots"]):
                    self.plot_selector.setCurrentIndex(self.plot_selector.findData(-1))
                else:
                    names = [MODES[self.mode_key]["plots"][i][0] for i in visible]
                    self.plot_selector.setItemText(self.plot_selector.findData(-2), "Selecionados: " + ", ".join(names))
                    self.plot_selector.setCurrentIndex(self.plot_selector.findData(-2))
                self.plot_selector.blockSignals(False)
            else:
                self.plot_selector.blockSignals(True)
                visible = self.canvas.visible_plot_indices()
                target = visible[0] if len(visible) == 1 else (-1 if len(visible) == len(MODES[self.mode_key]["plots"]) else -2)
                self.plot_selector.setCurrentIndex(self.plot_selector.findData(target))
                self.plot_selector.blockSignals(False)
        else:
            self.canvas.set_selected_plot(int(idx))
        self.load_plot_label_fields()
        self._update_plots()

    def apply_axis_labels(self):
        idx = self.plot_selector.currentData()
        if idx is None or idx < 0:
            QMessageBox.information(self, "Gráfico", "Selecione um gráfico específico para alterar título e eixos.")
            return
        self.canvas.set_custom_labels(int(idx), self.plot_title.text(), self.plot_x.text(), self.plot_y.text())
        self._update_plots()

    def show_help(self):
        meta = MODES[self.mode_key]
        extra = (
            "\n\nCampos comuns:\n"
            "Porta, Baud e Timeout ficam na faixa superior e valem para todas as abas. "
            "O botão Saída OFF também é global.\n"
            "O fator de correção 4 pontas multiplica a resistência calculada quando a ligação está em 4 fios, "
            "permitindo registrar correções geométricas ou de configuração experimental."
        )
        QMessageBox.information(self, f"Ajuda - {meta['tab']}", meta.get("help", meta["description"]) + extra)

    def build_config(self) -> AcquisitionConfig:
        cfg = AcquisitionConfig(mode=self.mode_key)
        cfg.port = self.window.current_port()
        cfg.baudrate = int(self.window.current_baud())
        cfg.timeout_s = float(self.window.timeout.value())
        cfg.wire = self.wire.currentText()
        cfg.save_folder = self.folder.text().strip()
        cfg.file_base = sanitize_filename_base(self.file_base.text(), self.mode_key.upper())
        cfg.file_format = self.file_format.currentText()
        cfg.save_enabled = self.save_enabled.isChecked()
        cfg.autorange = self.autorange.isChecked()
        for name, widget in self.fields.items():
            if isinstance(widget, QDoubleSpinBox):
                setattr(cfg, name, float(widget.value()))
            elif isinstance(widget, QSpinBox):
                setattr(cfg, name, int(widget.value()))
        return cfg

    def start(self):
        if self.thread is not None:
            QMessageBox.warning(self, "Aquisição", "Já existe uma aquisição em andamento nesta aba.")
            return
        if self.window.instrument_busy(exclude=self):
            QMessageBox.warning(self, "Instrumento ocupado", "Finalize a medição ou aquisição em andamento antes de iniciar outra.")
            return
        cfg = self.build_config()
        self.rows = []
        self.canvas.reset()
        self.log.clear()
        self.thread = QThread()
        self.worker = AcquisitionWorker(cfg)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.status.connect(self.window.set_status)
        self.worker.status.connect(self.set_local_status)
        self.worker.status.connect(self.log.appendPlainText)
        self.worker.point.connect(self.on_point)
        self.worker.error.connect(lambda msg: QMessageBox.critical(self, "Erro", msg))
        self.worker.finished.connect(self.on_finished)
        self.progress.setRange(0, 0)
        self.progress.setFormat("Aquisição em andamento")
        self.local_status.setText("Resultado: aquisição iniciada; aguardando primeiro ponto.")
        self.thread.start()
        self.window.set_status("Aquisição iniciada.")

    def stop(self):
        if self.worker is not None:
            self.worker.request_stop()
            self.window.set_status("Parada solicitada. A saída será desligada ao finalizar a iteração atual.")

    def on_finished(self, message: str, saved_path: str):
        if self.thread is not None:
            self.thread.quit()
            self.thread.wait()
        self.thread = None
        self.worker = None
        self.progress.setRange(0, 1)
        self.progress.setValue(1)
        self.progress.setFormat("Finalizado")
        if saved_path:
            self.log.appendPlainText(f"Arquivo salvo ponto a ponto: {saved_path}")
            self.local_status.setText(f"Resultado: {message} Arquivo salvo em {saved_path}")
            self.window.set_status(f"{message} Arquivo: {saved_path}")
        else:
            self.local_status.setText(f"Resultado: {message}")
            self.window.set_status(message)

    def on_point(self, row: dict):
        self.rows.append(row)
        resumo = (
            f"ponto {row.get('Amostra', '--')} | fase {row.get('Fase', '--')} | "
            f"V={row.get('Tensao_V', float('nan')):.6g} V | "
            f"I={row.get('Corrente_mA', float('nan')):.6g} mA | "
            f"R={row.get('Resistencia_corrigida_ohm', row.get('Resistencia_ohm', float('nan'))):.6g} Ω"
        )
        self.local_status.setText(f"Resultado: {resumo}")
        self.progress.setFormat(resumo[:80])
        self._update_plots()

    def _series_for_plot(self, plot_index: int, data: List[dict]):
        t = [r.get("Tempo_s") for r in data]
        v = [r.get("Tensao_V") for r in data]
        im = [r.get("Corrente_mA") for r in data]
        rr = [r.get("Resistencia_corrigida_ohm", r.get("Resistencia_ohm")) for r in data]
        mapping = {
            "ivr": {0: (v, im), 1: (t, rr), 2: (t, im)},
            "cycle_iv": {0: (v, im), 1: (t, im), 2: (t, rr)},
            "v_const": {0: (t, im), 1: (t, rr)},
            "v_alt": {0: (v, im), 1: (t, im), 2: (t, v)},
            "i_const": {0: (t, v), 1: (t, rr)},
            "rxt": {0: (t, rr), 1: (t, im)},
        }
        return mapping.get(self.mode_key, {}).get(plot_index, ([], []))

    def _update_plots(self):
        data = self.rows[-5000:]
        for ax in self.canvas.axes:
            idx = ax._keithler_plot_index
            labels = self.canvas.custom_labels[idx]
            ax.clear()
            ax.grid(True)
            ax.set_title(labels["title"])
            ax.set_xlabel(labels["xlabel"])
            ax.set_ylabel(labels["ylabel"])
            x, y = self._series_for_plot(idx, data)
            ax.plot(x, y, marker="o", linewidth=1)
        self.canvas.draw_idle()


class QuickMeasureTab(QWidget):
    """Medições comuns com uma única leitura e saída desligada ao terminar."""

    def __init__(self, parent_window: "MainWindow", kind: str, four_wire: bool, title_text: str):
        super().__init__()
        self.window = parent_window
        self.measure_kind = kind
        self.four_wire = four_wire
        self.title_text = title_text
        self.thread = None
        self.worker = None
        self.rows = []
        self._build_ui()

    def _build_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        splitter = QSplitter(Qt.Horizontal)
        root.addWidget(splitter)

        left_container = QWidget()
        left_container.setMinimumWidth(320)
        left_container.setMaximumWidth(460)
        left = QVBoxLayout(left_container)
        left.setContentsMargins(10, 10, 10, 10)
        splitter.addWidget(left_container)
        title = QLabel(self.title_text)
        title.setStyleSheet("font-size: 16pt; font-weight: 700;")
        left.addWidget(title)
        info = QLabel("Clique em Medir. A saída é ligada apenas durante a leitura e desligada automaticamente.")
        info.setWordWrap(True)
        left.addWidget(info)

        box = QGroupBox("Configuração simples")
        grid = QGridLayout(box)
        left.addWidget(box)
        self.test_current = QDoubleSpinBox()
        self.test_current.setRange(-1000.0, 1000.0)
        self.test_current.setDecimals(6)
        self.test_current.setValue(0.1)
        self.test_current_label = QLabel("Corrente de teste (mA):")
        grid.addWidget(self.test_current_label, 0, 0)
        grid.addWidget(self.test_current, 0, 1)

        self.voltage_limit = QDoubleSpinBox()
        self.voltage_limit.setRange(0.001, 200.0)
        self.voltage_limit.setDecimals(3)
        self.voltage_limit.setValue(20.0)
        self.voltage_limit_label = QLabel("Limite de tensão (V):")
        grid.addWidget(self.voltage_limit_label, 1, 0)
        grid.addWidget(self.voltage_limit, 1, 1)

        self.current_limit = QDoubleSpinBox()
        self.current_limit.setRange(0.000001, 1000.0)
        self.current_limit.setDecimals(6)
        self.current_limit.setValue(10.0)
        self.current_limit_label = QLabel("Limite de corrente (mA):")
        grid.addWidget(self.current_limit_label, 2, 0)
        grid.addWidget(self.current_limit, 2, 1)

        self.nplc = QDoubleSpinBox()
        self.nplc.setRange(0.01, 10.0)
        self.nplc.setDecimals(2)
        self.nplc.setValue(1.0)
        grid.addWidget(QLabel("NPLC:"), 3, 0)
        grid.addWidget(self.nplc, 3, 1)

        self.btn_measure = QPushButton("Medir")
        self.btn_measure.setObjectName("Primary")
        self.btn_measure.clicked.connect(self.measure)
        grid.addWidget(self.btn_measure, 4, 0, 1, 2)

        left.addStretch(1)

        right_container = QWidget()
        right = QVBoxLayout(right_container)
        right.setContentsMargins(8, 8, 8, 8)
        splitter.addWidget(right_container)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([370, 950])

        result_box = QGroupBox("Última medição")
        result_layout = QVBoxLayout(result_box)
        self.main_result = QLabel("Aguardando medição")
        self.main_result.setObjectName("MeasureResult")
        self.main_result.setAlignment(Qt.AlignCenter)
        self.details = QLabel("Tensão: —     Corrente: —     Resistência: —")
        self.details.setAlignment(Qt.AlignCenter)
        result_layout.addWidget(self.main_result)
        result_layout.addWidget(self.details)
        right.addWidget(result_box)

        self.history_figure = Figure(figsize=(7, 3.5), dpi=100)
        self.history_canvas = FigureCanvas(self.history_figure)
        self.history_ax = self.history_figure.add_subplot(111)
        right.addWidget(self.history_canvas, 3)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Ponto", "Horário", "Tensão (V)", "Corrente (mA)", "Resistência (Ω)"])
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        right.addWidget(self.table, 2)

        actions = QHBoxLayout()
        self.btn_copy_txt = QPushButton("Copiar TXT")
        self.btn_save_graph = QPushButton("Salvar gráfico")
        self.btn_clear = QPushButton("Limpar pontos")
        self.btn_copy_txt.clicked.connect(self.copy_txt)
        self.btn_save_graph.clicked.connect(self.save_graph)
        self.btn_clear.clicked.connect(self.clear_history)
        actions.addWidget(self.btn_copy_txt)
        actions.addWidget(self.btn_save_graph)
        actions.addWidget(self.btn_clear)
        actions.addStretch(1)
        right.addLayout(actions)
        self._update_fields()
        self._update_history_plot()

    def _update_fields(self):
        kind = self.measure_kind
        resistance = kind == "resistance"
        current = kind == "current"
        self.test_current_label.setVisible(resistance)
        self.test_current.setVisible(resistance)
        self.voltage_limit_label.setVisible(kind in ("resistance", "voltage"))
        self.voltage_limit.setVisible(kind in ("resistance", "voltage"))
        self.current_limit_label.setVisible(current)
        self.current_limit.setVisible(current)

    def measure(self):
        if self.thread is not None:
            return
        if self.window.instrument_busy(exclude=self):
            QMessageBox.warning(self, "Instrumento ocupado", "Finalize a aquisição em andamento antes de medir.")
            return
        cfg = QuickMeasureConfig(
            kind=self.measure_kind,
            port=self.window.current_port(),
            baudrate=self.window.current_baud(),
            timeout_s=float(self.window.timeout.value()),
            test_current_ma=float(self.test_current.value()),
            current_limit_ma=float(self.current_limit.value()),
            voltage_limit_v=float(self.voltage_limit.value()),
            four_wire=self.four_wire,
            nplc=float(self.nplc.value()),
        )
        self.btn_measure.setEnabled(False)
        self.main_result.setText("Medindo…")
        self.thread = QThread()
        self.worker = QuickMeasureWorker(cfg)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self._show_result)
        self.worker.error.connect(self._show_error)
        self.worker.finished.connect(self.thread.quit)
        self.worker.error.connect(self.thread.quit)
        self.thread.finished.connect(self._cleanup)
        self.thread.start()
        self.window.set_status("Medição rápida em andamento.")

    def _show_result(self, result: dict):
        kind = result["kind"]
        if kind == "voltage":
            main = f"{result['voltage_v']:.8g} V"
        elif kind == "current":
            main = f"{result['current_ma']:.8g} mA"
        else:
            main = f"{result['resistance_ohm']:.8g} Ω"
        self.main_result.setText(main)
        self.details.setText(
            f"Tensão: {result['voltage_v']:.8g} V     "
            f"Corrente: {result['current_ma']:.8g} mA     "
            f"Resistência: {result['resistance_ohm']:.8g} Ω"
        )
        result["point"] = len(self.rows) + 1
        result["timestamp"] = datetime.now().strftime("%H:%M:%S")
        self.rows.append(result)
        self._append_table_row(result)
        self._update_history_plot()
        self.window.set_status("Medição concluída; saída desligada automaticamente.")

    def _append_table_row(self, result: dict):
        row_index = self.table.rowCount()
        self.table.insertRow(row_index)
        values = [
            str(result["point"]), result["timestamp"],
            f"{result['voltage_v']:.10g}", f"{result['current_ma']:.10g}",
            f"{result['resistance_ohm']:.10g}",
        ]
        for column, value in enumerate(values):
            item = QTableWidgetItem(value)
            item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_index, column, item)
        self.table.scrollToBottom()

    def _primary_series(self):
        points = [row["point"] for row in self.rows]
        if self.measure_kind == "voltage":
            return points, [row["voltage_v"] for row in self.rows], "Tensão (V)"
        if self.measure_kind == "current":
            return points, [row["current_ma"] for row in self.rows], "Corrente (mA)"
        return points, [row["resistance_ohm"] for row in self.rows], "Resistência (Ω)"

    def _update_history_plot(self):
        x, y, ylabel = self._primary_series()
        self.history_ax.clear()
        self.history_ax.grid(True, alpha=0.35)
        self.history_ax.set_title(f"Histórico — {self.title_text}")
        self.history_ax.set_xlabel("Ponto")
        self.history_ax.set_ylabel(ylabel)
        if x:
            self.history_ax.plot(x, y, marker="o", linewidth=1.4)
        self.history_figure.tight_layout(pad=1.5)
        self.history_canvas.draw_idle()

    def copy_txt(self):
        if not self.rows:
            QMessageBox.information(self, "Copiar TXT", "Ainda não há pontos medidos nesta aba.")
            return
        lines = ["Ponto\tHorario\tTensao_V\tCorrente_mA\tResistencia_ohm"]
        for row in self.rows:
            lines.append(
                f"{row['point']}\t{row['timestamp']}\t{row['voltage_v']:.12g}\t"
                f"{row['current_ma']:.12g}\t{row['resistance_ohm']:.12g}"
            )
        QApplication.clipboard().setText("\n".join(lines))
        self.window.set_status(f"{len(self.rows)} ponto(s) copiado(s) como TXT.")

    def save_graph(self):
        if not self.rows:
            QMessageBox.information(self, "Salvar gráfico", "Ainda não há pontos medidos nesta aba.")
            return
        default_name = self.title_text.lower().replace(" ", "_").replace("—", "-") + ".png"
        path, selected_filter = QFileDialog.getSaveFileName(
            self, "Salvar gráfico", default_name,
            "Imagem PNG (*.png);;PDF (*.pdf);;SVG (*.svg)"
        )
        if not path:
            return
        if not any(path.lower().endswith(ext) for ext in (".png", ".pdf", ".svg")):
            extension = ".pdf" if "PDF" in selected_filter else ".svg" if "SVG" in selected_filter else ".png"
            path += extension
        self.history_figure.savefig(path, dpi=200, bbox_inches="tight")
        self.window.set_status(f"Gráfico salvo em {path}")

    def clear_history(self):
        if not self.rows:
            return
        self.rows.clear()
        self.table.setRowCount(0)
        self.main_result.setText("Aguardando medição")
        self.details.setText("Tensão: —     Corrente: —     Resistência: —")
        self._update_history_plot()
        self.window.set_status("Histórico da aba limpo; nenhum arquivo foi alterado.")

    def _show_error(self, message: str):
        self.main_result.setText("Falha na medição")
        QMessageBox.critical(self, "Erro de medição", message)
        self.window.set_status("Falha na medição; saída desligada.")

    def _cleanup(self):
        self.thread.deleteLater()
        self.thread = None
        self.worker = None
        self.btn_measure.setEnabled(True)

    def show_help(self):
        QMessageBox.information(
            self, "Ajuda — MEASURE",
            "Medições rápidas fazem uma única leitura e desligam a saída automaticamente. "
            "Para resistência, escolha 2 ou 4 fios e uma corrente de teste segura. "
            "O resultado usa sempre tensão e corrente realmente medidas."
        )


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("KEITHLEY Organic Thin-Film Analyzer - Keithley 2420")
        self.setMinimumSize(820, 560)
        self.setStyleSheet(stylesheet())
        self._build_ui()
        self._fit_to_screen()

    def _fit_to_screen(self):
        screen = QApplication.primaryScreen()
        if screen is None:
            self.resize(1280, 760)
            return
        area = screen.availableGeometry()
        width = min(1440, max(820, int(area.width() * 0.92)))
        height = min(900, max(560, int(area.height() * 0.90)))
        self.resize(width, height)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QFrame()
        header.setObjectName("Header")
        h = QGridLayout(header)
        title = QLabel("LayTech | KEITHLEY Organic Thin-Film Analyzer")
        title.setObjectName("HeaderTitle")
        self.subtitle = QLabel("Keithley 2420 organizado em MEASURE e SOURCE")
        self.subtitle.setObjectName("HeaderSubtitle")
        self.btn_help_top = QPushButton("Ajuda da aba")
        self.btn_help_top.setObjectName("HelpTop")
        self.btn_help_top.setToolTip("Explica a aba selecionada")
        self.btn_help_top.clicked.connect(self.show_current_tab_help)
        h.addWidget(title, 0, 0)
        h.addWidget(self.subtitle, 1, 0)
        h.addWidget(self.btn_help_top, 0, 1, 2, 1, Qt.AlignRight | Qt.AlignVCenter)
        h.setColumnStretch(0, 1)
        root.addWidget(header)

        conn = QGroupBox("Conexão do instrumento")
        conn.setObjectName("ConnectionBox")
        conn.setMaximumHeight(72)
        cg = QGridLayout(conn)
        cg.setContentsMargins(10, 8, 10, 8)
        cg.setHorizontalSpacing(8)
        root.addWidget(conn)
        self.port = QComboBox()
        self.refresh_ports()
        self.baud = QComboBox()
        self.baud.addItems(["1200", "2400", "4800", "9600", "19200", "38400", "57600", "115200"])
        self.baud.setCurrentText("19200")
        self.timeout = QDoubleSpinBox()
        self.timeout.setRange(0.1, 120.0)
        self.timeout.setValue(5.0)
        self.timeout.setDecimals(1)
        btn_refresh = QPushButton("Atualizar")
        btn_idn = QPushButton("Testar *IDN?")
        btn_off = QPushButton("Saída OFF")
        btn_off.setObjectName("Danger")
        btn_refresh.clicked.connect(self.refresh_ports)
        btn_idn.clicked.connect(self.test_idn)
        btn_off.clicked.connect(self.safe_off)
        cg.addWidget(QLabel("Porta"), 0, 0)
        cg.addWidget(self.port, 0, 1)
        cg.addWidget(QLabel("Baud"), 0, 2)
        cg.addWidget(self.baud, 0, 3)
        cg.addWidget(QLabel("Timeout (s)"), 0, 4)
        cg.addWidget(self.timeout, 0, 5)
        cg.addWidget(btn_refresh, 0, 6)
        cg.addWidget(btn_idn, 0, 7)
        cg.addWidget(btn_off, 0, 8)
        cg.setColumnStretch(9, 1)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.tabBar().setUsesScrollButtons(True)
        root.addWidget(self.tabs, 1)
        measure_page = QWidget()
        measure_layout = QVBoxLayout(measure_page)
        measure_layout.setContentsMargins(0, 0, 0, 0)
        self.measure_tabs = QTabWidget()
        self.measure_tabs.setDocumentMode(True)
        self.measure_tabs.tabBar().setUsesScrollButtons(True)
        measure_layout.addWidget(self.measure_tabs)
        self.tabs.addTab(measure_page, "MEASURE")
        measure_defs = [
            ("voltage", False, "1. Tensão"),
            ("current", False, "2. Corrente"),
            ("resistance", False, "3. Resistência — 2 fios"),
            ("resistance", True, "4. Resistência — 4 fios"),
        ]
        self.quick_measure_tabs = []
        for kind, four_wire, label in measure_defs:
            tab = QuickMeasureTab(self, kind, four_wire, label)
            self.quick_measure_tabs.append(tab)
            self.measure_tabs.addTab(tab, label)

        source_page = QWidget()
        source_layout = QVBoxLayout(source_page)
        source_layout.setContentsMargins(0, 0, 0, 0)
        self.source_tabs = QTabWidget()
        self.source_tabs.setDocumentMode(True)
        self.source_tabs.tabBar().setUsesScrollButtons(True)
        source_layout.addWidget(self.source_tabs)
        self.tabs.addTab(source_page, "SOURCE")
        self.mode_tabs = {}
        for key, meta in MODES.items():
            tab = ModeTab(key, self)
            self.mode_tabs[key] = tab
            self.source_tabs.addTab(tab, meta["tab"])

        self.status = QLabel("Status: aguardando.")
        self.status.setMinimumHeight(28)
        self.status.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        root.addWidget(self.status)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "subtitle"):
            self.subtitle.setVisible(self.width() >= 980)

    def show_current_tab_help(self):
        tab = self.measure_tabs.currentWidget() if self.tabs.currentIndex() == 0 else self.source_tabs.currentWidget()
        if hasattr(tab, "show_help"):
            tab.show_help()

    def current_port(self) -> str:
        return self.port.currentText().strip() or "AUTO"

    def current_baud(self) -> int:
        return int(self.baud.currentText())

    def refresh_ports(self):
        current = self.port.currentText() if hasattr(self, "port") else "AUTO"
        ports = Keithley24xxSerial.list_ports()
        self.port.clear()
        self.port.addItems(ports)
        if current in ports:
            self.port.setCurrentText(current)

    def set_status(self, text: str):
        self.status.setText(f"Status: {text}")

    def instrument_busy(self, exclude=None) -> bool:
        operations = [*self.quick_measure_tabs, *self.mode_tabs.values()]
        return any(item is not exclude and item.thread is not None for item in operations)

    def test_idn(self):
        inst = Keithley24xxSerial()
        try:
            inst.cfg.port = self.current_port()
            inst.cfg.baudrate = self.current_baud()
            inst.cfg.timeout_s = float(self.timeout.value())
            inst.connect()
            QMessageBox.information(self, "Identificação", f"Porta: {inst.port_used}\nIDN: {inst.idn}")
            self.set_status(f"Instrumento detectado em {inst.port_used}: {inst.idn}")
        except Exception as exc:
            QMessageBox.critical(self, "Erro de comunicação", str(exc))
            self.set_status("Falha no teste de comunicação.")
        finally:
            inst.close()

    def safe_off(self):
        inst = Keithley24xxSerial()
        try:
            inst.cfg.port = self.current_port()
            inst.cfg.baudrate = self.current_baud()
            inst.cfg.timeout_s = float(self.timeout.value())
            inst.connect(open_only=True)
            inst.safe_off()
            self.set_status("Comando :OUTP OFF enviado.")
        except Exception as exc:
            QMessageBox.warning(self, "Saída OFF", f"Não foi possível enviar :OUTP OFF.\n{exc}")
        finally:
            inst.close()
