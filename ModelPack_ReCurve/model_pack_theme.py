"""Local ReCurve-inspired appearance; never changes Maya's application palette."""
from PySide6 import QtCore, QtGui, QtWidgets


class Dialog(QtWidgets.QDialog):
    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        painter.setPen(QtGui.QPen(QtGui.QColor('#353940'), 1))
        painter.setBrush(QtGui.QColor('#282b30'))
        painter.drawRoundedRect(QtCore.QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), 13, 13)
        painter.end()


STYLE = """
QDialog { background: #282b30; border: 1px solid #353940; border-radius: 13px; }
QWidget { color: #f1f2f3; font-family: 'Segoe UI'; font-size: 12px; }
QLabel { background: transparent; border: none; }
QPushButton, QToolButton {
    background: #393d43; border: 1px solid #464b53; border-radius: 9px;
    padding: 5px 9px; min-height: 20px;
}
QPushButton:hover, QToolButton:hover { background: #454a51; border-color: #68717a; }
QPushButton:pressed, QToolButton:pressed { background: #30353a; }
QPushButton:checked, QPushButton[primary="true"] {
    background: #d3e4dd; color: #202c32; border-color: #d3e4dd;
}
QPushButton:checked:hover, QPushButton[primary="true"]:hover { background: #e1eee8; }
QPushButton:disabled { color: #797f87; background: #303339; border-color: #3b3f45; }
QSpinBox, QDoubleSpinBox, QComboBox, QLineEdit {
    background: #393d43; color: #f1f2f3; border: 1px solid #464b53;
    border-radius: 9px; padding: 5px 8px; min-height: 20px;
    selection-background-color: #d3e4dd; selection-color: #202c32;
}
QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QLineEdit:focus { border-color: #a6c7bb; }
QSpinBox::up-button, QDoubleSpinBox::up-button { width: 19px; border: none; }
QSpinBox::down-button, QDoubleSpinBox::down-button { width: 19px; border: none; }
QGroupBox { border: 1px solid #464b53; border-radius: 9px; margin-top: 10px; padding: 9px; }
QGroupBox::title { subcontrol-origin: margin; left: 9px; padding: 0 4px; }
QListWidget { background: #30343a; border: 1px solid #464b53; border-radius: 9px; padding: 4px; }
QListWidget::item { padding: 5px; border-radius: 4px; }
QListWidget::item:selected { background: #d3e4dd; color: #202c32; }
QCheckBox { spacing: 7px; background: transparent; }
QCheckBox::indicator { width: 14px; height: 14px; border: 1px solid #69717a; border-radius: 4px; background: #393d43; }
QCheckBox::indicator:checked { background: #d3e4dd; border-color: #d3e4dd; }
QMenu { background: #282b30; border: 1px solid #464b53; padding: 6px; }
QMenu::item { padding: 6px 20px; border-radius: 5px; }
QMenu::item:selected { background: #454a51; }
QMenu::separator { height: 1px; background: #464b53; margin: 5px; }
QToolTip { background: #282b30; color: #e5e9ed; border: 1px solid #555e66; padding: 5px; }
QFrame#modelPackHeader { background: transparent; border: none; }
QLabel#modelPackTitle { font-size: 15px; }
QPushButton#modelPackClose { background: transparent; color: #a3aab4; border: none; font-size: 20px; padding: 0; min-height: 24px; }
QPushButton#modelPackClose:hover { color: white; background: #454a51; }
"""


class TitleBar(QtWidgets.QFrame):
    """A draggable compact title bar with a real close action."""
    def __init__(self, window):
        super().__init__(window)
        self.setObjectName('modelPackHeader')
        self._window = window
        self._offset = None
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 7)
        title = QtWidgets.QLabel('Model Pack', self)
        title.setObjectName('modelPackTitle')
        title.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
        layout.addWidget(title)
        layout.addStretch()
        close = QtWidgets.QPushButton('\u00d7', self)
        close.setObjectName('modelPackClose')
        close.setFixedSize(24, 24)
        close.setToolTip('Закрыть')
        close.setAutoDefault(False)
        close.clicked.connect(window.close)
        layout.addWidget(close)

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self._offset = event.globalPosition().toPoint() - self._window.pos()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._offset is not None and event.buttons() & QtCore.Qt.LeftButton:
            self._window.move(event.globalPosition().toPoint() - self._offset)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._offset = None
        super().mouseReleaseEvent(event)


def apply(window):
    window.setWindowFlag(QtCore.Qt.FramelessWindowHint, True)
    window.setAttribute(QtCore.Qt.WA_TranslucentBackground)
    window.setStyleSheet(STYLE)
