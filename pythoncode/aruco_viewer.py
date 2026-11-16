"""A small Qt editor and viewer for custom binary ArUco markers.

Install:
    python -m pip install PySide6 numpy

Run:
    python aruco_viewer.py

Load a Python file containing either ``custom_markers = {name: array, ...}``
or separate assignments such as ``marker1 = np.array([[...], ...])``.
Python files are read with a restricted AST literal parser; they are not
executed. JSON dictionaries, .npy arrays, and .npz collections are supported
too. OpenCV is not needed for editing or for exporting the PNG preview.
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)


def normalize_marker(value: Any, name: str = "marker") -> np.ndarray:
    """Return a validated square uint8 array containing only zeroes and ones."""
    try:
        bits = np.asarray(value)
    except Exception as exc:
        raise ValueError(f"{name} could not be converted to an array: {exc}") from exc
    if bits.ndim != 2 or bits.shape[0] != bits.shape[1]:
        raise ValueError(f"{name} must be a square 2D binary array.")
    if bits.shape[0] < 2:
        raise ValueError(f"{name} must be at least 2 by 2.")
    try:
        valid = np.isin(bits, [0, 1]).all()
    except Exception:
        valid = False
    if not valid:
        raise ValueError(f"{name} may contain only 0 and 1.")
    return np.ascontiguousarray(bits, dtype=np.uint8)


def _safe_python_arrays(path: Path) -> dict[str, np.ndarray]:
    """Read array literals from a Python file without executing the file."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    values: dict[str, Any] = {}

    def literal(node: ast.AST) -> Any:
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, (ast.List, ast.Tuple)):
            parts = [literal(element) for element in node.elts]
            return parts if isinstance(node, ast.List) else tuple(parts)
        if isinstance(node, ast.Name) and node.id in values:
            return values[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            number = literal(node.operand)
            return -number if isinstance(node.op, ast.USub) else number
        if isinstance(node, ast.Dict):
            return {literal(key): literal(value) for key, value in zip(node.keys, node.values)}
        if isinstance(node, ast.Call):
            # Accept only np.array([...]) / array([...]) and ignore dtype=...;
            # no arbitrary function calls from the source file are evaluated.
            func_name = node.func.id if isinstance(node.func, ast.Name) else (
                node.func.attr if isinstance(node.func, ast.Attribute) else ""
            )
            if func_name != "array" or not node.args:
                raise ValueError("Only np.array([...]) literal calls are supported in Python files.")
            return literal(node.args[0])
        raise ValueError(f"Unsupported Python expression in marker data: {ast.dump(node, include_attributes=False)}")

    for statement in tree.body:
        if isinstance(statement, (ast.Assign, ast.AnnAssign)):
            targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
            expression = statement.value
            if expression is None:
                continue
            try:
                value = literal(expression)
            except (ValueError, KeyError, TypeError):
                continue
            for target in targets:
                if isinstance(target, ast.Name):
                    values[target.id] = value

    # Prefer the named dictionary used by the companion custom_aruco.py.
    marker_mapping = values.get("custom_markers")
    if isinstance(marker_mapping, dict):
        source = marker_mapping
    else:
        # Also support a source file made of just marker1, marker2, ... arrays.
        source = {
            name: value
            for name, value in values.items()
            if name not in {"custom_markers"}
            and isinstance(value, (list, tuple, np.ndarray))
            and np.asarray(value).ndim == 2
        }

    markers: dict[str, np.ndarray] = {}
    for name, value in source.items():
        try:
            markers[str(name)] = normalize_marker(value, str(name))
        except ValueError:
            # A file can contain unrelated 2D arrays; report only if it was in
            # the explicit marker dictionary, where invalid data is actionable.
            if marker_mapping is not None:
                raise
    if not markers:
        raise ValueError("No square binary arrays found. Expected custom_markers or marker1-style assignments.")
    return markers


def load_markers(path: Path) -> dict[str, np.ndarray]:
    """Load marker grids from .py, .json, .npy, or .npz files."""
    suffix = path.suffix.lower()
    if suffix == ".py":
        return _safe_python_arrays(path)
    if suffix == ".json":
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            raw = {"marker1": raw}
        if not isinstance(raw, dict):
            raise ValueError("JSON must contain a marker array or a name-to-array object.")
        return {str(name): normalize_marker(bits, str(name)) for name, bits in raw.items()}
    if suffix == ".npy":
        return {path.stem: normalize_marker(np.load(path, allow_pickle=False), path.stem)}
    if suffix == ".npz":
        with np.load(path, allow_pickle=False) as archive:
            return {name: normalize_marker(archive[name], name) for name in archive.files}
    raise ValueError("Choose a .py, .json, .npy, or .npz file.")


class MarkerCanvas(QWidget):
    """Click-to-toggle square grid with a rendered ArUco-style preview."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.bits = np.zeros((5, 5), dtype=np.uint8)
        self.setMinimumSize(360, 360)
        self.setMouseTracking(True)

    def set_bits(self, bits: np.ndarray) -> None:
        self.bits = normalize_marker(bits)
        self.update()

    def paintEvent(self, event: Any) -> None:  # noqa: N802 - Qt API name
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.fillRect(self.rect(), QColor("#f3f5f7"))

        # Keep the square centered and leave a white quiet zone outside the
        # solid black marker border, matching the usual printable tag layout.
        side = max(40, min(self.width(), self.height()) - 56)
        x0 = (self.width() - side) // 2
        y0 = (self.height() - side) // 2
        margin = max(12, side // 10)
        cell = side / (len(self.bits) + 2)
        total = cell * (len(self.bits) + 2)
        left = x0 + (side - total) / 2
        top = y0 + (side - total) / 2

        painter.fillRect(int(left - margin), int(top - margin), int(total + 2 * margin), int(total + 2 * margin), QColor("white"))
        painter.fillRect(int(left), int(top), int(total), int(total), QColor("black"))
        for row in range(len(self.bits)):
            for col in range(len(self.bits)):
                color = QColor("white") if self.bits[row, col] else QColor("black")
                painter.fillRect(
                    int(left + (col + 1) * cell),
                    int(top + (row + 1) * cell),
                    int(np.ceil(cell)),
                    int(np.ceil(cell)),
                    color,
                )
        painter.setPen(QPen(QColor("#555b63"), 1))
        painter.drawRect(int(left), int(top), int(total), int(total))
        painter.end()

    def mousePressEvent(self, event: Any) -> None:  # noqa: N802 - Qt API name
        if event.button() != Qt.MouseButton.LeftButton:
            return
        side = max(40, min(self.width(), self.height()) - 56)
        cell = side / (len(self.bits) + 2)
        total = cell * (len(self.bits) + 2)
        left = (self.width() - total) / 2
        top = (self.height() - total) / 2
        col = int((event.position().x() - left) / cell) - 1
        row = int((event.position().y() - top) / cell) - 1
        if 0 <= row < len(self.bits) and 0 <= col < len(self.bits):
            self.bits[row, col] ^= 1
            self.update()
            self.parent().marker_edited()  # type: ignore[attr-defined]


class ArucoViewer(QMainWindow):
    """Main window: browse, edit, and export a custom marker dictionary."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Custom ArUco Marker Viewer")
        self.resize(900, 600)
        self.markers: dict[str, np.ndarray] = {"marker1": np.zeros((5, 5), dtype=np.uint8)}
        self.source_path: Path | None = None
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        root = QWidget()
        layout = QVBoxLayout(root)
        toolbar = QHBoxLayout()
        self.open_button = QPushButton("Open dictionary…")
        self.open_button.clicked.connect(self.open_dictionary)
        self.previous_button = QPushButton("← Previous")
        self.previous_button.clicked.connect(lambda: self.step_marker(-1))
        self.next_button = QPushButton("Next →")
        self.next_button.clicked.connect(lambda: self.step_marker(1))
        self.marker_select = QComboBox()
        self.marker_select.currentIndexChanged.connect(self.select_marker)
        toolbar.addWidget(self.open_button)
        toolbar.addWidget(self.previous_button)
        toolbar.addWidget(self.marker_select, 1)
        toolbar.addWidget(self.next_button)
        layout.addLayout(toolbar)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        self.canvas = MarkerCanvas(self)
        left_layout.addWidget(self.canvas, 1)
        self.hint = QLabel("Click cells to toggle bits. 1 = white cell; 0 = black cell.")
        self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        left_layout.addWidget(self.hint)

        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        form = QFormLayout()
        self.size_spin = QSpinBox()
        self.size_spin.setRange(2, 16)
        self.size_spin.setValue(5)
        self.size_spin.valueChanged.connect(self.resize_grid)
        self.count_label = QLabel()
        self.id_label = QLabel()
        form.addRow("Grid size", self.size_spin)
        form.addRow("Dictionary entries", self.count_label)
        form.addRow("OpenCV marker ID", self.id_label)
        right_layout.addLayout(form)

        self.add_button = QPushButton("Add current design to dictionary")
        self.add_button.clicked.connect(self.add_marker)
        self.delete_button = QPushButton("Delete selected marker")
        self.delete_button.clicked.connect(self.delete_marker)
        self.save_png_button = QPushButton("Export marker PNG…")
        self.save_png_button.clicked.connect(self.save_png)
        self.export_button = QPushButton("Export Python dictionary…")
        self.export_button.clicked.connect(self.export_python)
        for button in (self.add_button, self.delete_button, self.save_png_button, self.export_button):
            right_layout.addWidget(button)
        right_layout.addStretch(1)
        self.status = QLabel("Open a dictionary or draw a marker.")
        self.status.setWordWrap(True)
        right_layout.addWidget(self.status)

        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([620, 260])
        layout.addWidget(splitter, 1)
        self.setCentralWidget(root)

    def current_name(self) -> str:
        return self.marker_select.currentText() or next(iter(self.markers))

    def refresh(self, preferred_name: str | None = None) -> None:
        selected = preferred_name or self.current_name()
        self.marker_select.blockSignals(True)
        self.marker_select.clear()
        self.marker_select.addItems(self.markers.keys())
        if selected in self.markers:
            self.marker_select.setCurrentText(selected)
        self.marker_select.blockSignals(False)
        name = self.current_name()
        bits = self.markers[name]
        self.canvas.set_bits(bits)
        self.size_spin.blockSignals(True)
        self.size_spin.setValue(bits.shape[0])
        self.size_spin.blockSignals(False)
        marker_id = list(self.markers).index(name)
        self.count_label.setText(str(len(self.markers)))
        self.id_label.setText(f"{marker_id} ({name})")
        self.delete_button.setEnabled(len(self.markers) > 1)
        self.previous_button.setEnabled(len(self.markers) > 1)
        self.next_button.setEnabled(len(self.markers) > 1)

    def marker_edited(self) -> None:
        self.markers[self.current_name()] = self.canvas.bits.copy()
        self.status.setText(f"Edited {self.current_name()} — unsaved changes are in the current session.")

    def select_marker(self, index: int) -> None:
        if index >= 0 and self.markers:
            self.refresh(self.marker_select.itemText(index))

    def step_marker(self, amount: int) -> None:
        if not self.markers:
            return
        index = (self.marker_select.currentIndex() + amount) % len(self.markers)
        self.marker_select.setCurrentIndex(index)

    def resize_grid(self, size: int) -> None:
        if not self.markers:
            return
        name = self.current_name()
        old = self.markers[name]
        new = np.zeros((size, size), dtype=np.uint8)
        overlap = min(size, old.shape[0])
        new[:overlap, :overlap] = old[:overlap, :overlap]
        self.markers[name] = new
        self.refresh(name)
        self.status.setText(f"Resized {name} to {size} × {size}; overlapping cells were kept.")

    def open_dictionary(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Open marker dictionary",
            "",
            "Marker data (*.py *.json *.npy *.npz);;All files (*)",
        )
        if not filename:
            return
        try:
            loaded = load_markers(Path(filename))
            self._check_consistent_sizes(loaded)
            self.markers = loaded
            self.source_path = Path(filename)
            self.refresh(next(iter(loaded)))
            self.status.setText(f"Loaded {len(loaded)} marker(s) from {filename}")
        except Exception as exc:
            QMessageBox.critical(self, "Could not load markers", str(exc))

    @staticmethod
    def _check_consistent_sizes(markers: dict[str, np.ndarray]) -> None:
        sizes = {bits.shape for bits in markers.values()}
        if not markers:
            raise ValueError("The file contains no markers.")
        if len(sizes) > 1:
            raise ValueError("Markers in one ArUco dictionary must all use the same grid size.")

    def add_marker(self) -> None:
        name = "marker1"
        number = 1
        while name in self.markers:
            number += 1
            name = f"marker{number}"
        self.markers[name] = self.canvas.bits.copy()
        self.refresh(name)
        self.status.setText(f"Added {name}. It shares the current design; click cells to change it.")

    def delete_marker(self) -> None:
        if len(self.markers) <= 1:
            return
        name = self.current_name()
        names = list(self.markers)
        next_name = names[max(0, names.index(name) - 1)]
        del self.markers[name]
        self.refresh(next_name)
        self.status.setText(f"Deleted {name} from the in-memory dictionary.")

    def save_png(self) -> None:
        name = self.current_name()
        filename, _ = QFileDialog.getSaveFileName(self, "Export marker PNG", f"{name}.png", "PNG image (*.png)")
        if not filename:
            return
        # Render each logical cell as a large crisp block with a black border
        # and white quiet zone; dimensions scale with the grid size.
        cell = 120
        margin = 120
        total = (len(self.canvas.bits) + 2) * cell
        image = QImage(total + 2 * margin, total + 2 * margin, QImage.Format.Format_RGB32)
        image.fill(QColor("white"))
        painter = QPainter(image)
        painter.fillRect(margin, margin, total, total, QColor("black"))
        for row in range(len(self.canvas.bits)):
            for col in range(len(self.canvas.bits)):
                if self.canvas.bits[row, col]:
                    painter.fillRect(margin + (col + 1) * cell, margin + (row + 1) * cell, cell, cell, QColor("white"))
        painter.end()
        if not image.save(filename, "PNG"):
            QMessageBox.critical(self, "Export failed", f"Could not write {filename}")
            return
        self.status.setText(f"Wrote {filename}")

    def export_python(self) -> None:
        filename, _ = QFileDialog.getSaveFileName(
            self, "Export Python dictionary", "custom_markers.py", "Python file (*.py)"
        )
        if not filename:
            return
        lines = ["\"\"\"Custom marker arrays exported by aruco_viewer.py.\"\"\"", "import numpy as np", ""]
        for name, bits in self.markers.items():
            lines.append(f"{name} = np.array(")
            lines.append("    [")
            lines.extend(f"        {row.tolist()}," for row in bits)
            lines.extend(["    ],", "    dtype=np.uint8,", ")", ""])
        lines.append("custom_markers = {")
        lines.extend(f"    {name!r}: {name}," for name in self.markers)
        lines.append("}")
        Path(filename).write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.status.setText(f"Exported {len(self.markers)} marker(s) to {filename}")


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Custom ArUco Marker Viewer")
    window = ArucoViewer()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
