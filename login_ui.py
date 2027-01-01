"""Sign-in, password recovery, and the window that routes into the workspace."""
from __future__ import annotations

import hmac
import secrets
import time
from typing import Any, Callable

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLineEdit, QMainWindow, QProgressBar, QScrollArea, QStackedWidget, QVBoxLayout, QWidget,
)

from auth_store import DEMO_ACCOUNTS, AuthStore
from prefs import Preferences
from store import new_state
from ui import icons, theme
from ui.backdrop import Backdrop
from ui.components import button, label
from ui.window import MainWindow

RECOVERY_TTL_SECONDS = 300


def password_field(name: str, placeholder: str) -> QLineEdit:
    """Password input with an in-field show/hide button."""
    field = QLineEdit()
    field.setEchoMode(QLineEdit.EchoMode.Password)
    field.setPlaceholderText(placeholder)
    field.setAccessibleName(name)
    action = field.addAction(icons.icon("eye", theme.colors["muted"]), QLineEdit.ActionPosition.TrailingPosition)
    action.setText("Show password")
    action.setToolTip("Show password")

    def toggle() -> None:
        hidden = field.echoMode() == QLineEdit.EchoMode.Password
        field.setEchoMode(QLineEdit.EchoMode.Normal if hidden else QLineEdit.EchoMode.Password)
        action.setIcon(icons.icon("eye_off" if hidden else "eye", theme.colors["muted"]))
        action.setText("Hide password" if hidden else "Show password")
        action.setToolTip(action.text())

    action.triggered.connect(toggle)
    field.toggle_action = action
    return field


def add_field(layout: QVBoxLayout, title: str, field: QLineEdit, extra: QWidget | None = None) -> Any:
    caption = label(title, "fieldLabel")
    caption.setBuddy(field)
    error = label("", "error", True)
    error.hide()
    field.setAccessibleName(title)
    if extra is None:
        layout.addWidget(caption)
    else:
        row = QHBoxLayout()
        row.addWidget(caption, 1)
        row.addWidget(extra)
        layout.addLayout(row)
    layout.addWidget(field)
    layout.addWidget(error)
    field.textChanged.connect(lambda _text: mark(field, error, ""))
    return error


def mark(field: QLineEdit, error: Any, message: str) -> None:
    error.setText(message)
    error.setVisible(bool(message))
    field.setProperty("invalid", bool(message))
    field.setAccessibleDescription(message)
    field.style().unpolish(field)
    field.style().polish(field)


class LoginWidget(Backdrop):
    def __init__(self, store: AuthStore, on_authenticated: Callable[[dict[str, str]], None]):
        super().__init__()
        self.store, self.on_authenticated = store, on_authenticated
        self.recovery_username = self.recovery_code = ""
        self.recovery_expiry = 0.0
        self.setObjectName("authScreen")
        self.countdown = QTimer(self)
        self.countdown.timeout.connect(self.tick)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        body.setObjectName("scrollBody")
        row = QHBoxLayout(body)
        row.addStretch(1)
        card = QFrame()
        card.setObjectName("authCard")
        card.setFixedWidth(430)
        inner = QVBoxLayout(card)
        inner.setContentsMargins(28, 20, 28, 20)
        inner.addWidget(label("Forensara Cyber Triage", "brand"))
        self.forms = [self._login_form(), self._recovery_form()]
        for form in self.forms:
            inner.addWidget(form)
        self.form_index = 0
        row.addWidget(card, 0, Qt.AlignmentFlag.AlignVCenter)
        row.addStretch(1)
        self.scroll.setWidget(body)
        outer.addWidget(self.scroll)
        self.show_form(0)

    def show_form(self, index: int) -> None:
        self.form_index = index
        for number, form in enumerate(self.forms):
            form.setVisible(number == index)
        (self.username if index == 0 else self.recovery_user).setFocus()

    def _login_form(self) -> QWidget:
        page = QWidget()
        page.setObjectName("authForm")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(6)
        layout.addWidget(label("Sign in", "authHeading"))
        self.username = QLineEdit()
        self.username.setPlaceholderText("Username")
        self.username_error = add_field(layout, "Username", self.username)
        self.password = password_field("Password", "Password")
        forgot = button("Forgot password?", "link", on_click=lambda: self.show_form(1))
        forgot.setAutoDefault(False)
        self.password_error = add_field(layout, "Password", self.password, forgot)
        self.login_error = label("", "error", True)
        layout.addWidget(self.login_error)
        self.sign_in_button = button("Sign in", "primary", on_click=self.sign_in)
        layout.addWidget(self.sign_in_button)
        self.loading = QProgressBar()
        self.loading.setRange(0, 0)
        self.loading.setAccessibleName("Signing in")
        self.loading.hide()
        layout.addWidget(self.loading)
        self.username.returnPressed.connect(self.sign_in)
        self.password.returnPressed.connect(self.sign_in)

        layout.addSpacing(8)
        layout.addWidget(label("Or choose a demo account", "fieldLabel"))
        chooser = QHBoxLayout()
        self.demo_buttons = {}
        for username, _password, role, display_name in DEMO_ACCOUNTS:
            choice = button(role, on_click=lambda u=username: self.choose_demo(u))
            choice.setToolTip(f"{display_name}: fills in the sign-in form")
            choice.setAccessibleName(f"Use {role} demo account")
            chooser.addWidget(choice)
            self.demo_buttons[username] = choice
        layout.addLayout(chooser)
        layout.addWidget(label("Prototype sign-in only. Do not use real passwords or sensitive evidence.", "muted", True))
        return page

    def choose_demo(self, username: str) -> None:
        seeded = next(password for name, password, *_ in DEMO_ACCOUNTS if name == username)
        self.username.setText(username)
        self.password.setText(seeded)
        self.login_error.clear()
        self.sign_in_button.setFocus()

    def sign_in(self) -> None:
        if not self.sign_in_button.isEnabled():
            return
        mark(self.username, self.username_error, "" if self.username.text().strip() else "Enter your username.")
        mark(self.password, self.password_error, "" if self.password.text() else "Enter your password.")
        self.login_error.clear()
        if not self.username.text().strip():
            self.username.setFocus()
            return
        if not self.password.text():
            self.password.setFocus()
            return
        self._busy(True)
        QTimer.singleShot(150, self, self._authenticate)  # lets the loading state paint first

    def _busy(self, busy: bool) -> None:
        self.sign_in_button.setEnabled(not busy)
        self.sign_in_button.setText("Signing in…" if busy else "Sign in")
        self.loading.setVisible(busy)

    def _authenticate(self) -> None:
        account = self.store.authenticate(self.username.text(), self.password.text())
        self._busy(False)
        self.password.clear()
        if account is None:
            self.login_error.setText("Username or password is incorrect. If you changed a demo password, type the new one.")
            self.password.setFocus()
            return
        self.on_authenticated(account)

    def _recovery_form(self) -> QWidget:
        page = QWidget()
        page.setObjectName("authForm")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(5)
        back = button("‹ Back to sign in", "link", on_click=lambda: self.show_form(0))
        layout.addWidget(back)
        layout.addWidget(label("Reset your password", "authHeading"))
        self.recovery_user = QLineEdit()
        self.recovery_user.setPlaceholderText("Account username")
        self.user_error = add_field(layout, "Username", self.recovery_user)
        send = button("Generate recovery code", on_click=self.send_recovery_code)
        layout.addWidget(send)
        self.recovery_message = label("The demo code will appear here. No email or SMS is sent.", "muted", True)
        self.recovery_message.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.expiry_label = label("", "sectionTitle")
        layout.addWidget(self.recovery_message)
        layout.addWidget(self.expiry_label)
        self.code_input = QLineEdit()
        self.code_input.setPlaceholderText("6-digit code")
        self.code_input.setMaxLength(6)
        self.code_error = add_field(layout, "Recovery code", self.code_input)
        self.new_password = password_field("New password", "At least 8 characters")
        self.new_error = add_field(layout, "New password", self.new_password)
        self.confirm_password = password_field("Confirm new password", "Repeat the new password")
        self.confirm_error = add_field(layout, "Confirm new password", self.confirm_password)
        self.recovery_error = label("", "error", True)
        layout.addWidget(self.recovery_error)
        layout.addWidget(button("Save new password", "primary", on_click=self.reset_password))
        self.recovery_user.returnPressed.connect(self.send_recovery_code)
        for field in (self.code_input, self.new_password, self.confirm_password):
            field.returnPressed.connect(self.reset_password)
        return page

    def send_recovery_code(self) -> None:
        username = self.recovery_user.text().strip().lower()
        self.recovery_error.clear()
        self.recovery_username = self.recovery_code = ""
        self.countdown.stop()
        self.expiry_label.clear()
        if not username or not self.store.account_exists(username):
            mark(self.recovery_user, self.user_error,
                 "Enter your username." if not username else "No matching local demo account.")
            return
        self.recovery_username = username
        self.recovery_code = f"{secrets.randbelow(1_000_000):06d}"
        self.recovery_expiry = time.monotonic() + RECOVERY_TTL_SECONDS
        self.recovery_message.setText(f"Demo recovery code: {self.recovery_code} (shown here because nothing is emailed).")
        self.countdown.start(1000)
        self.tick()
        self.code_input.setFocus()

    def tick(self) -> None:
        remaining = int(self.recovery_expiry - time.monotonic() + 0.999)
        if remaining <= 0 or not self.recovery_code:
            self.countdown.stop()
            if self.recovery_code:
                self.recovery_code = ""
                self.expiry_label.setText("Code expired. Generate a new one.")
            return
        self.expiry_label.setText(f"Code expires in {remaining // 60}:{remaining % 60:02d}")

    def reset_password(self) -> None:
        self.recovery_error.clear()
        code_ok = bool(self.recovery_code) and time.monotonic() <= self.recovery_expiry
        code_ok = code_ok and hmac.compare_digest(self.code_input.text().strip().encode(), self.recovery_code.encode())
        problems = [
            (self.code_input, self.code_error, "" if code_ok else "Enter a valid, unexpired recovery code."),
            (self.new_password, self.new_error, "" if len(self.new_password.text()) >= 8 else "Use at least 8 characters."),
            (self.confirm_password, self.confirm_error,
             "" if self.new_password.text() == self.confirm_password.text() else "The passwords do not match."),
        ]
        for field, error, message in problems:
            mark(field, error, message)
        first = next((field for field, _error, message in problems if message), None)
        if first:
            first.setFocus()
            return
        if not self.store.set_password(self.recovery_username, self.new_password.text()):
            self.recovery_error.setText("That account could not be updated. Request a new code and try again.")
            return
        username = self.recovery_username
        self._clear_recovery()
        self.show_form(0)
        self.username.setText(username)
        self.password.setFocus()
        self.login_error.setText("Password updated. Sign in with your new password.")

    def _clear_recovery(self) -> None:
        self.countdown.stop()
        self.recovery_code = self.recovery_username = ""
        for field in (self.recovery_user, self.code_input, self.new_password, self.confirm_password):
            field.clear()
        self.expiry_label.clear()
        self.recovery_message.setText("The demo code will appear here. No email or SMS is sent.")

    def reset_for_logout(self) -> None:
        self.username.clear()
        self.password.clear()
        self.login_error.clear()
        self._clear_recovery()
        self.show_form(0)


class AuthAppWindow(QMainWindow):
    """Top-level window. Demo records are shared between sign-ins until the app closes."""

    def __init__(self, store: AuthStore | None = None):
        super().__init__()
        self.setWindowTitle("Forensara | Cyber Triage")
        self.setMinimumSize(960, 640)
        self.resize(1360, 860)
        self.store = store or AuthStore()
        self.state = new_state()
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        self.workspace: MainWindow | None = None
        self.login = self._new_login()

    def _new_login(self) -> LoginWidget:
        theme.apply_theme()
        self.setWindowTitle("Sign in — Forensara Cyber Triage")
        login = LoginWidget(self.store, self.open_workspace)
        self.stack.addWidget(login)
        self.stack.setCurrentWidget(login)
        login.username.setFocus()
        return login

    def open_workspace(self, account: dict[str, str]) -> None:
        prefs = Preferences(self.store.path.parent / "preferences.json", account["username"])
        self.workspace = MainWindow(
            role=account["role"], actor=account["display_name"], username=account["username"],
            state=self.state, prefs=prefs, auth=self.store, on_logout=self.log_out,
        )
        self.workspace.setWindowFlags(Qt.WindowType.Widget)
        self.stack.addWidget(self.workspace)
        self.stack.setCurrentWidget(self.workspace)
        self.stack.removeWidget(self.login)
        self.login.deleteLater()
        self.workspace._sync_nav()  # title now applies to this top-level window

    def log_out(self) -> None:
        old = self.workspace
        self.workspace = None
        self.login = self._new_login()
        if old is not None:
            self.stack.removeWidget(old)
            old.deleteLater()

    def closeEvent(self, event: Any) -> None:
        if self.workspace is not None and not self.workspace.confirm_discard("Close"):
            event.ignore()
            return
        event.accept()
