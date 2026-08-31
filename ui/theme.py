KEITHLER_NAVY = "#061C35"
KEITHLER_BLUE = "#0B5C8A"
KEITHLER_LIGHT = "#F4F8FB"
KEITHLER_BORDER = "#C9D6DF"
KEITHLER_DANGER = "#B83A3A"
KEITHLER_TEXT = "#062B45"


def stylesheet() -> str:
    return f"""
    QMainWindow {{
        background: {KEITHLER_LIGHT};
        color: {KEITHLER_TEXT};
        font-family: Segoe UI, Arial;
        font-size: 10pt;
    }}
    QLabel#HeaderTitle {{ color: white; font-size: 15pt; font-weight: 700; }}
    QLabel#HeaderSubtitle {{ color: #D9EAF5; font-size: 9.5pt; }}
    QFrame#Header {{ background: {KEITHLER_NAVY}; }}
    QWidget {{ selection-background-color: {KEITHLER_BLUE}; }}
    QGroupBox {{
        border: 1px solid {KEITHLER_BORDER};
        border-radius: 8px;
        margin-top: 10px;
        padding: 6px;
        font-weight: 600;
        color: {KEITHLER_TEXT};
    }}
    QGroupBox#ConnectionBox {{
        margin-top: 6px;
        padding: 4px;
    }}
    QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; }}
    QPushButton {{
        min-height: 26px;
        border-radius: 6px;
        border: 1px solid {KEITHLER_BORDER};
        background: #EDF4F8;
        color: {KEITHLER_TEXT};
        padding: 1px 10px;
    }}
    QPushButton:hover {{ background: #DCECF6; }}
    QPushButton:pressed {{ background: #C9E0EE; }}
    QPushButton:disabled {{ color: #8094A3; background: #EEF2F4; }}
    QPushButton#Primary {{ background: {KEITHLER_BLUE}; color: white; font-weight: 700; }}
    QPushButton#Stop {{ background: #FCE8E6; color: {KEITHLER_DANGER}; border-color: #E3A7A7; font-weight: 700; }}
    QPushButton#Stop:hover {{ background: #F7D4D0; }}
    QPushButton#Danger {{ background: {KEITHLER_DANGER}; color: white; font-weight: 700; }}
    QPushButton#HelpTop {{ background: #EAF2F8; color: {KEITHLER_TEXT}; font-weight: 700; padding: 2px 14px; }}
    QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {{
        min-height: 23px;
        border: 1px solid {KEITHLER_BORDER};
        border-radius: 5px;
        background: white;
        padding-left: 4px;
    }}
    QTabWidget::pane {{ border: 1px solid {KEITHLER_BORDER}; background: white; border-radius: 5px; }}
    QTabBar::tab {{ min-width: 90px; padding: 8px 14px; background: #EAF2F8; border: 1px solid {KEITHLER_BORDER}; color: {KEITHLER_TEXT}; }}
    QTabBar::tab:selected {{ background: {KEITHLER_BLUE}; color: white; font-weight: 700; }}
    QTabBar::tab:hover:!selected {{ background: #DCECF6; }}
    QLabel#LocalStatus {{
        border: 1px solid {KEITHLER_BORDER};
        border-radius: 6px;
        background: white;
        padding: 6px;
        font-weight: 600;
    }}
    QFrame#AcquisitionControls {{
        background: #F4F8FB;
        border: 1px solid {KEITHLER_BORDER};
        border-radius: 8px;
    }}
    QFrame#AcquisitionControls QPushButton {{ min-height: 36px; font-size: 10.5pt; }}
    QLabel#MeasureResult {{
        color: {KEITHLER_BLUE};
        font-size: 24pt;
        font-weight: 700;
        padding: 18px;
    }}
    QLabel#Hint {{ color: #607D8B; font-size: 9pt; font-weight: 400; }}
    QProgressBar {{
        border: 1px solid {KEITHLER_BORDER};
        border-radius: 6px;
        background: white;
        min-height: 22px;
        text-align: center;
    }}
    QProgressBar::chunk {{ background: {KEITHLER_BLUE}; border-radius: 5px; }}
    QPlainTextEdit {{ border: 1px solid {KEITHLER_BORDER}; background: white; }}
    QTableWidget {{ border: 1px solid {KEITHLER_BORDER}; background: white; alternate-background-color: #F4F8FB; gridline-color: #DCE6EC; }}
    QHeaderView::section {{ background: #EAF2F8; color: {KEITHLER_TEXT}; padding: 5px; border: 0; border-right: 1px solid {KEITHLER_BORDER}; font-weight: 600; }}
    QSplitter::handle {{ background: #DCE6EC; width: 3px; }}
    QScrollArea {{ border: none; background: transparent; }}
    """
