"""Ventana de confirmación con el estilo de la app."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from nochebeat.i18n import tr


class ConfirmDialog(QDialog):
    def __init__(self, parent, title, detail, text, ok=None, danger=False, cancel=True,
                 cancel_text=None):
        super().__init__(parent)
        self.setModal(True)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumWidth(380)
        self.setMaximumWidth(460)

        heading = QLabel(title)
        heading.setObjectName("heading")
        heading.setWordWrap(True)
        body = [heading]
        if detail:
            name = QLabel(detail)
            name.setObjectName("song")
            name.setWordWrap(True)
            name.setTextFormat(Qt.PlainText)
            body.append(name)
        note = QLabel(text)
        note.setObjectName("muted")
        note.setWordWrap(True)
        note.setTextFormat(Qt.PlainText)
        body.append(note)

        self.cancel_button = QPushButton(cancel_text or tr("Cancelar"))
        self.ok_button = QPushButton(ok or tr("Aceptar"))
        self.ok_button.setObjectName("danger" if danger else "accent")
        for button in (self.cancel_button, self.ok_button):
            button.setAutoDefault(False)
            button.setCursor(Qt.PointingHandCursor)
            button.setMinimumHeight(40)
        self.cancel_button.clicked.connect(self.reject)
        self.ok_button.clicked.connect(self.accept)
        buttons = QHBoxLayout()
        buttons.addStretch()
        if cancel:
            buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.ok_button)
        (self.cancel_button if cancel else self.ok_button).setDefault(True)

        card = QFrame()
        card.setObjectName("card")
        inner = QVBoxLayout(card)
        inner.setContentsMargins(24, 22, 24, 20)
        inner.setSpacing(10)
        for widget in body:
            inner.addWidget(widget)
        inner.addSpacing(8)
        inner.addLayout(buttons)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(card)

    def showEvent(self, event):
        super().showEvent(event)
        (self.cancel_button if self.cancel_button.isVisibleTo(self) else self.ok_button).setFocus()
