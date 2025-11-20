import sys
import time
import math
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QComboBox, QLabel,
                             QColorDialog, QSlider)
from PyQt6.QtGui import QPainter, QColor, QPen, QFont
from PyQt6.QtCore import Qt, QPoint


class RasterCanvas(QWidget):
    def __init__(self):
        super().__init__()
        self.grid_size = 20  # Стартовый размер клетки
        self.pixels = []  # Список пикселей: {'x': int, 'y': int, 'color': QColor}
        self.current_color = QColor("red")
        self.start_point = None

        # Настройка фона
        self.setAutoFillBackground(True)
        p = self.palette()
        p.setColor(self.backgroundRole(), Qt.GlobalColor.white)
        self.setPalette(p)

    def set_grid_size(self, size):
        """Меняем размер клетки и перерисовываем"""
        self.grid_size = size
        self.update()

    def clear_canvas(self):
        self.pixels = []
        self.update()

    def set_color(self, color):
        self.current_color = color

    def snap_to_grid(self, x, y):
        """Экран -> Сетка"""
        if self.grid_size == 0: return 0, 0
        return x // self.grid_size, y // self.grid_size

    def add_pixel(self, gx, gy, color):
        """Сохраняем ЛОГИЧЕСКИЕ координаты (не экранные)"""
        self.pixels.append({'x': gx, 'y': gy, 'color': color})

    def paintEvent(self, event):
        painter = QPainter(self)

        w = self.width()
        h = self.height()
        gs = self.grid_size


        draw_grid_lines = gs >= 4

        # 1. Рисуем сетку
        if draw_grid_lines:
            grid_pen = QPen(QColor("#e0e0e0"))
            grid_pen.setWidth(1)
            painter.setPen(grid_pen)

            # Вертикальные
            for x in range(0, w, gs):
                painter.drawLine(x, 0, x, h)
            # Горизонтальные
            for y in range(0, h, gs):
                painter.drawLine(0, y, w, y)

        # 2. Оси координат
        axis_pen = QPen(Qt.GlobalColor.black)
        axis_pen.setWidth(2)
        painter.setPen(axis_pen)
        painter.drawLine(0, 0, w, 0)
        painter.drawLine(0, 0, 0, h)

        # 3. Подписи
        if gs >= 10:
            font = QFont("Arial", max(8, gs // 3))
            painter.setFont(font)

            step = 1
            if gs < 15:
                step = 5
            elif gs < 30:
                step = 2

            # X
            for i in range(0, w // gs, step):
                painter.drawText(i * gs + 2, 15, str(i))
            # Y
            for i in range(0, h // gs, step):
                painter.drawText(2, i * gs + 15, str(i))

        # 4. Рисуем пиксели
        # Мы просто умножаем сохраненные координаты на ТЕКУЩИЙ grid_size
        for p in self.pixels:
            px = p['x'] * gs
            py = p['y'] * gs

            # Проверка, чтобы не рисовать за пределами (опционально)
            if px < w and py < h:
                painter.fillRect(px, py, gs, gs, p['color'])

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position()
            self.start_point = self.snap_to_grid(int(pos.x()), int(pos.y()))

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.start_point:
            pos = event.position()
            end_point = self.snap_to_grid(int(pos.x()), int(pos.y()))

            window = self.window()
            if isinstance(window, RasterAlgorithmsApp):
                window.run_algorithm(self.start_point, end_point)

            self.start_point = None
            self.update()


class RasterAlgorithmsApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Лабораторная работа №3 (PyQt6)")
        self.resize(1200, 800)

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)

        # --- ВЕРХНЯЯ ПАНЕЛЬ ---
        controls_layout = QHBoxLayout()

        # 1. Алгоритм
        self.combo_algo = QComboBox()
        self.combo_algo.addItems([
            "Пошаговый алгоритм",
            "Алгоритм ЦДА (DDA)",
            "Алгоритм Брезенхема (Линия)",
            "Алгоритм Брезенхема (Окружность)"
        ])
        controls_layout.addWidget(QLabel("Алгоритм:"))
        controls_layout.addWidget(self.combo_algo)

        # 2. Цвет
        self.btn_color = QPushButton("Цвет")
        self.btn_color.clicked.connect(self.choose_color)
        self.btn_color.setStyleSheet("background-color: red; color: white; font-weight: bold;")
        controls_layout.addWidget(self.btn_color)

        # 3. МАСШТАБ (Slider) --- НОВОЕ ---
        controls_layout.addWidget(QLabel(" |  Масштаб:"))
        self.slider_scale = QSlider(Qt.Orientation.Horizontal)
        self.slider_scale.setRange(5, 100)  # От 5px до 100px
        self.slider_scale.setValue(20)
        self.slider_scale.setFixedWidth(150)
        self.slider_scale.valueChanged.connect(self.change_scale)
        controls_layout.addWidget(self.slider_scale)

        self.lbl_scale_val = QLabel("20 px")
        controls_layout.addWidget(self.lbl_scale_val)

        # 4. Разделитель и Очистка
        controls_layout.addWidget(QLabel(" | "))
        btn_clear = QPushButton("Очистить")
        btn_clear.clicked.connect(self.clear_screen)
        controls_layout.addWidget(btn_clear)

        # 5. Время
        controls_layout.addStretch()
        self.lbl_time = QLabel("Время: 0.000 ms")
        self.lbl_time.setStyleSheet("font-weight: bold; font-size: 14px;")
        controls_layout.addWidget(self.lbl_time)

        layout.addLayout(controls_layout)

        # --- ХОЛСТ ---
        self.canvas = RasterCanvas()
        layout.addWidget(self.canvas)

    def change_scale(self, value):
        self.canvas.set_grid_size(value)
        self.lbl_scale_val.setText(f"{value} px")

    def choose_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.canvas.set_color(color)
            self.btn_color.setStyleSheet(f"background-color: {color.name()}; color: white;")

    def clear_screen(self):
        self.canvas.clear_canvas()

    def run_algorithm(self, p1, p2):
        x0, y0 = p1
        x1, y1 = p2
        algo = self.combo_algo.currentText()
        color = self.canvas.current_color

        start_time = time.perf_counter()

        if algo == "Пошаговый алгоритм":
            self.algo_step(x0, y0, x1, y1, color)
        elif algo == "Алгоритм ЦДА (DDA)":
            self.algo_dda(x0, y0, x1, y1, color)
        elif algo == "Алгоритм Брезенхема (Линия)":
            self.algo_bresenham_line(x0, y0, x1, y1, color)
        elif algo == "Алгоритм Брезенхема (Окружность)":
            radius = int(math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2))
            self.algo_bresenham_circle(x0, y0, radius, color)

        end_time = time.perf_counter()
        self.lbl_time.setText(f"Время: {(end_time - start_time) * 1000:.4f} ms")

    # --- АЛГОРИТМЫ
    def algo_step(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        x, y = x0, y0
        if dx > dy:
            error = dx // 2
            for _ in range(dx + 1):
                self.canvas.add_pixel(x, y, color)
                error -= dy
                if error < 0:
                    y += sy
                    error += dx
                x += sx
        else:
            error = dy // 2
            for _ in range(dy + 1):
                self.canvas.add_pixel(x, y, color)
                error -= dx
                if error < 0:
                    x += sx
                    error += dy
                y += sy

    def algo_dda(self, x0, y0, x1, y1, color):
        dx = x1 - x0
        dy = y1 - y0
        steps = max(abs(dx), abs(dy))
        if steps == 0:
            self.canvas.add_pixel(x0, y0, color)
            return
        x_inc = dx / steps
        y_inc = dy / steps
        x, y = x0, y0
        for _ in range(steps + 1):
            self.canvas.add_pixel(round(x), round(y), color)
            x += x_inc
            y += y_inc

    def algo_bresenham_line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.canvas.add_pixel(x0, y0, color)
            if x0 == x1 and y0 == y1: break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def algo_bresenham_circle(self, x0, y0, radius, color):
        x = radius
        y = 0
        radius_error = 1 - x
        while x >= y:
            points = [(x0 + x, y0 + y), (x0 + y, y0 + x), (x0 - y, y0 + x), (x0 - x, y0 + y),
                      (x0 - x, y0 - y), (x0 - y, y0 - y), (x0 + y, y0 - x), (x0 + x, y0 - y)]
            for px, py in points:
                self.canvas.add_pixel(px, py, color)
            y += 1
            if radius_error < 0:
                radius_error += 2 * y + 1
            else:
                x -= 1
                radius_error += 2 * (y - x + 1)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = RasterAlgorithmsApp()
    window.show()
    sys.exit(app.exec())