from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QFormLayout,
    QScrollArea
)


class CerealDetails(QWidget):
    FIELDS = {
        "cereal_id": "ID",
        "manufacturer_name": "Manufacturer",
        "cereal_type_name": "Type",
        "calories": "Calories",
        "protein": "Protein",
        "fat": "Fat",
        "sodium": "Sodium",
        "fiber": "Fiber",
        "carbohydrates": "Carbohydrates",
        "sugars": "Sugars",
        "potassium": "Potassium",
        "vitamins": "Vitamins",
        "shelf": "Shelf",
        "weight": "Weight",
        "cups": "Cups",
        "rating": "Rating"
    }

    def __init__(self):
        super().__init__()

        self.title = QLabel("Select a cereal")
        self.title.setWordWrap(True)
        self.title.setStyleSheet(
            "font-size: 18px; font-weight: bold;"
        )

        self.image = QLabel("No image available")
        self.image.setFixedHeight(200)
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.labels = {}

        self.form = QFormLayout()

        for field, name in self.FIELDS.items():
            label = QLabel("-")
            self.labels[field] = label
            self.form.addRow(name, label)

        self.set_id_visible(False)

        content_layout = QVBoxLayout()
        content_layout.addWidget(self.title)
        content_layout.addWidget(self.image)
        content_layout.addLayout(self.form)
        content_layout.addStretch()

        content = QWidget()
        content.setLayout(content_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)

        layout = QVBoxLayout(self)
        layout.addWidget(scroll)

    def set_id_visible(self, visible: bool) -> None:
        self.form.setRowVisible(self.labels["cereal_id"], visible)

    def set_cereal(self, cereal: dict) -> None:
        self.title.setText(cereal["name"])

        for field, label in self.labels.items():
            value = cereal.get(field)
            label.setText(
                "N/A" if value is None else str(value)
            )

    def set_image(self, data: bytes | None) -> None:
        self.image.clear()

        if data:
            pixmap = QPixmap()

            if pixmap.loadFromData(data):
                self.image.setPixmap(
                    pixmap.scaled(
                        240,
                        200,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation
                    )
                )
                return

        self.image.setText("No image available")

    def clear(self) -> None:
        self.title.setText("Select a cereal")
        self.set_image(None)

        for label in self.labels.values():
            label.setText("-")
