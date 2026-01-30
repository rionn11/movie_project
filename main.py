import sys
import sqlite3
from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QScrollArea, QLabel,
                             QMessageBox, QDialog, QLineEdit, QComboBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap, QFont


class DatabaseHandler:
    """Работа с базой данных"""

    def __init__(self):
        self.db_path = 'movies.db'

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def get_all_movies(self, sort_by="rating_desc"):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            order_clause = self.get_order_clause(sort_by)
            cursor.execute(f"SELECT * FROM movies {order_clause}")
            movies = cursor.fetchall()
            conn.close()
            return movies
        except Exception as e:
            print(f"Ошибка при получении фильмов: {e}")
            return []

    def get_movies_by_genre(self, genre, sort_by="rating_desc"):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            order_clause = self.get_order_clause(sort_by)
            cursor.execute(
                f"SELECT * FROM movies WHERE genre LIKE ? {order_clause}",
                (f'%{genre}%',)
            )
            movies = cursor.fetchall()
            conn.close()
            return movies
        except Exception as e:
            print(f"Ошибка при фильтрации по жанру: {e}")
            return []

    def get_favorite_movies(self, sort_by="rating_desc"):
        conn = self.get_connection()
        cursor = conn.cursor()
        order_clause = self.get_order_clause(sort_by)
        cursor.execute(f'''
            SELECT m.*, f.added_date 
            FROM movies m 
            JOIN favorites f ON m.id = f.movie_id 
            {order_clause}
        ''')
        movies = cursor.fetchall()
        conn.close()
        return movies

    def add_to_favorites(self, movie_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM favorites WHERE movie_id = ?", (movie_id,))

        existing_favorite = cursor.fetchone()
        if existing_favorite is not None:
            conn.close()
            return False

        cursor.execute("INSERT INTO favorites (movie_id) VALUES (?)", (movie_id,))
        conn.commit()
        conn.close()
        return True

    def remove_from_favorites(self, movie_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM favorites WHERE movie_id = ?", (movie_id,))
        conn.commit()
        conn.close()
        return True

    def is_favorite(self, movie_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM favorites WHERE movie_id = ?", (movie_id,))
        favorite_exists = cursor.fetchone() is not None
        conn.close()
        return favorite_exists

    def get_favorites_count(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM favorites")
        count = cursor.fetchone()[0]
        conn.close()
        return count

    def get_movie_count(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM movies")
        count = cursor.fetchone()[0]
        conn.close()
        return count

    def get_order_clause(self, sort_by):
        order_mapping = {
            "rating_desc": "ORDER BY rating DESC",
            "rating_asc": "ORDER BY rating ASC",
            "year_desc": "ORDER BY year DESC",
            "year_asc": "ORDER BY year ASC",
            "title_asc": "ORDER BY title ASC",
            "title_desc": "ORDER BY title DESC",
            "duration_desc": "ORDER BY duration DESC",
            "duration_asc": "ORDER BY duration ASC"
        }
        return order_mapping.get(sort_by, "ORDER BY rating DESC")


class MovieDialog(QDialog):
    def __init__(self, movie_data, db_handler, parent=None):
        super().__init__(parent)
        self.movie_data = movie_data
        self.db_handler = db_handler
        self.setup_ui()

    def setup_ui(self):
        self.setWindowTitle(f"{self.movie_data['title']} - Информация о фильме")
        self.setFixedSize(800, 650)
        self.setModal(True)

        layout = QVBoxLayout()

        # Заголовок с кнопкой избранного
        title_layout = QHBoxLayout()

        title_label = QLabel(self.movie_data['title'])
        title_label.setFont(QFont("Arial", 18, QFont.Bold))
        title_layout.addWidget(title_label)

        self.favorite_btn = QPushButton()
        self.update_favorite_button()
        self.favorite_btn.clicked.connect(self.toggle_favorite)
        self.favorite_btn.setFixedSize(40, 40)
        title_layout.addWidget(self.favorite_btn)

        layout.addLayout(title_layout)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)

        top_layout = QHBoxLayout()

        # Создаем красивую картинку
        poster_label = QLabel()
        poster_pixmap = self.create_beautiful_poster()
        poster_label.setPixmap(poster_pixmap)
        poster_label.setAlignment(Qt.AlignCenter)
        poster_label.setStyleSheet("border: 1px solid #ddd; border-radius: 10px;")

        top_layout.addWidget(poster_label)

        info_layout = QVBoxLayout()

        info_text = f"""
        <b>Год выпуска:</b> {self.movie_data['year']}<br><br>
        <b>Длительность:</b> {self.movie_data['duration']} мин.<br><br>
        <b>Оценка на Кинопоиске:</b> {self.movie_data['rating']}<br><br>
        <b>Страна:</b> {self.movie_data['country'] or 'Не указана'}<br><br>
        <b>Жанр:</b> {self.movie_data['genre'] or 'Не указан'}<br><br>
        <b>Режиссёр:</b> {self.movie_data['director'] or 'Не указан'}<br><br>

        <b>Актёры:</b><br>
        {self.movie_data['actors']}<br><br>
        """

        info_label = QLabel(info_text)
        info_label.setWordWrap(True)
        info_label.setFont(QFont("Arial", 10))
        info_layout.addWidget(info_label)

        top_layout.addLayout(info_layout)
        content_layout.addLayout(top_layout)

        description_label = QLabel(f"<b>Описание:</b><br>{self.movie_data['description']}")
        description_label.setWordWrap(True)
        description_label.setFont(QFont("Arial", 10))
        content_layout.addWidget(description_label)

        scroll_area.setWidget(content_widget)
        layout.addWidget(scroll_area)

        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self.close)
        close_btn.setFixedHeight(40)
        layout.addWidget(close_btn)

        self.setLayout(layout)

    def create_beautiful_poster(self):
        """Создание красивой картинки"""
        pixmap = QPixmap(300, 450)

        # Выбираем цвет в зависимости от жанра
        genre_colors = {
            'Драма': ('#E3F2FD', '#1976D2'),
            'Криминал': ('#FFEBEE', '#D32F2F'),
            'Фантастика': ('#F3E5F5', '#7B1FA2'),
            'Боевик': ('#FFF3E0', '#F57C00'),
            'Комедия': ('#F1F8E9', '#689F38'),
            'Фэнтези': ('#E8F5E8', '#388E3C'),
            'Триллер': ('#FCE4EC', '#C2185B'),
            'Исторический': ('#FFF8E1', '#FFA000'),
            'Мелодрама': ('#FCE4EC', '#C2185B'),
            'Биография': ('#E0F2F1', '#00796B'),
            'Приключения': ('#E8F5E8', '#388E3C'),
            'Мультфильм': ('#FFF3E0', '#F57C00'),
            'Мюзикл': ('#F3E5F5', '#7B1FA2'),
            'Военный': ('#FFEBEE', '#D32F2F'),
            'Детектив': ('#E3F2FD', '#1976D2'),
            'Романтика': ('#FCE4EC', '#C2185B'),
            'Музыка': ('#F3E5F5', '#7B1FA2'),
            'Вестерн': ('#FFF3E0', '#F57C00')
        }

        genre = self.movie_data['genre'] or 'Драма'
        main_genre = genre.split(',')[0].strip()
        bg_color, text_color = genre_colors.get(main_genre, ('#E3F2FD', '#1976D2'))

        # Заполняем фон градиентом
        pixmap.fill(QtGui.QColor(bg_color))

        painter = QtGui.QPainter(pixmap)

        # Рисуем красивую рамку
        painter.setPen(QtGui.QPen(QtGui.QColor(text_color), 3))
        painter.drawRoundedRect(10, 10, 280, 430, 15, 15)

        # Иконки жанров
        genre_icons = {
            'Драма': '🎭', 'Криминал': '🔫', 'Фантастика': '🚀',
            'Боевик': '💥', 'Комедия': '😂', 'Фэнтези': '🐉',
            'Триллер': '🔪', 'Исторический': '🏰', 'Мелодрама': '💕',
            'Биография': '📖', 'Приключения': '🗺️', 'Мультфильм': '🐭',
            'Мюзикл': '🎵', 'Военный': '🎖️', 'Детектив': '🔍',
            'Романтика': '🌹', 'Музыка': '🎵', 'Вестерн': '🤠'
        }

        icon = genre_icons.get(main_genre, '🎬')

        # Большая иконка жанра
        font = QFont("Arial", 48)
        painter.setFont(font)
        painter.setPen(QtGui.QColor(text_color))
        painter.drawText(100, 120, icon)

        # Название фильма
        font = QFont("Arial", 14, QFont.Bold)
        painter.setFont(font)
        painter.setPen(Qt.black)

        title = self.movie_data['title']
        # Разбиваем длинные названия на несколько строк
        words = title.split()
        lines = []
        current_line = ""

        for word in words:
            if current_line:
                test_line = current_line + " " + word
            else:
                test_line = word

            if painter.fontMetrics().boundingRect(test_line).width() < 260:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word

        if current_line:
            lines.append(current_line)

        # Ограничиваем максимум 3 строки
        lines = lines[:3]

        y_position = 180
        for line in lines:
            text_rect = painter.fontMetrics().boundingRect(line)
            x = (300 - text_rect.width()) // 2
            painter.drawText(x, y_position, line)
            y_position += 30

        # Год и рейтинг
        font = QFont("Arial", 12, QFont.Bold)
        painter.setFont(font)
        info = f"{self.movie_data['year']} • ★{self.movie_data['rating']}"
        text_rect = painter.fontMetrics().boundingRect(info)
        x = (300 - text_rect.width()) // 2
        painter.drawText(x, 230, info)

        # Жанр
        font = QFont("Arial", 11)
        painter.setFont(font)
        genre_text = main_genre
        text_rect = painter.fontMetrics().boundingRect(genre_text)
        x = (300 - text_rect.width()) // 2
        painter.drawText(x, 260, genre_text)

        # Длительность
        duration_text = f"{self.movie_data['duration']} мин"
        text_rect = painter.fontMetrics().boundingRect(duration_text)
        x = (300 - text_rect.width()) // 2
        painter.drawText(x, 290, duration_text)

        painter.end()
        return pixmap

    def update_favorite_button(self):
        is_fav = self.db_handler.is_favorite(self.movie_data['id'])
        if is_fav:
            self.favorite_btn.setText("❤️")
            self.favorite_btn.setToolTip("Удалить из избранного")
        else:
            self.favorite_btn.setText("🤍")
            self.favorite_btn.setToolTip("Добавить в избранное")

    def toggle_favorite(self):
        if self.db_handler.is_favorite(self.movie_data['id']):
            success = self.db_handler.remove_from_favorites(self.movie_data['id'])
            if success:
                QMessageBox.information(self, "Успех", "Фильм удален из избранного")
        else:
            success = self.db_handler.add_to_favorites(self.movie_data['id'])
            if success:
                QMessageBox.information(self, "Успех", "Фильм добавлен в избранное")

        self.update_favorite_button()
        if self.parent():
            self.parent().load_movies()


class MovieCatalog(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db_handler = DatabaseHandler()
        self.current_view = "all"
        self.setup_ui()
        self.load_movies()

    def setup_ui(self):
        self.setWindowTitle("Каталог фильмов by Egor Pichugin")
        self.setGeometry(100, 100, 1200, 800)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)

        title_label = QLabel("🎬 Каталог фильмов")
        title_label.setFont(QFont("Arial", 20, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title_label)

        # Панель фильтров и сортировки
        filter_layout = QHBoxLayout()

        # Переключение между всеми фильмами и избранными
        view_layout = QHBoxLayout()
        view_layout.addWidget(QLabel("Показать:"))

        self.view_all_btn = QPushButton("Все фильмы")
        self.view_all_btn.setCheckable(True)
        self.view_all_btn.setChecked(True)
        self.view_all_btn.clicked.connect(self.show_all_movies)
        view_layout.addWidget(self.view_all_btn)

        self.view_favorites_btn = QPushButton("Избранное")
        self.view_favorites_btn.setCheckable(True)
        self.view_favorites_btn.clicked.connect(self.show_favorites)
        view_layout.addWidget(self.view_favorites_btn)

        filter_layout.addLayout(view_layout)

        # Фильтр по жанру
        filter_layout.addWidget(QLabel("Жанр:"))
        self.genre_combo = QComboBox()
        self.genre_combo.addItem("Все жанры")
        self.genre_combo.addItems([
            "Драма", "Криминал", "Фантастика", "Боевик", "Комедия",
            "Фэнтези", "Триллер", "Исторический", "Мелодрама", "Биография",
            "Приключения", "Военный", "Детектив", "Романтика", "Музыка"
        ])
        self.genre_combo.currentTextChanged.connect(self.load_movies)
        filter_layout.addWidget(self.genre_combo)

        # Сортировка
        filter_layout.addWidget(QLabel("Сортировка:"))
        self.sort_combo = QComboBox()
        self.sort_combo.addItems([
            "Рейтинг (по убыванию)",
            "Рейтинг (по возрастанию)",
            "Год (новые сначала)",
            "Год (старые сначала)",
            "Название (А-Я)",
            "Название (Я-А)",
            "Длительность (по убыванию)",
            "Длительность (по возрастанию)"
        ])
        self.sort_combo.currentTextChanged.connect(self.load_movies)
        filter_layout.addWidget(self.sort_combo)

        filter_layout.addStretch()
        main_layout.addLayout(filter_layout)

        self.info_label = QLabel()
        self.info_label.setFont(QFont("Arial", 10))
        self.info_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.info_label)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)

        self.movies_container = QWidget()
        self.movies_layout = QVBoxLayout(self.movies_container)
        self.movies_layout.setAlignment(Qt.AlignTop)

        scroll_area.setWidget(self.movies_container)
        main_layout.addWidget(scroll_area)

        refresh_btn = QPushButton("Обновить список фильмов")
        refresh_btn.setFixedHeight(40)
        refresh_btn.clicked.connect(self.load_movies)
        main_layout.addWidget(refresh_btn)

    def show_all_movies(self):
        self.view_all_btn.setChecked(True)
        self.view_favorites_btn.setChecked(False)
        self.current_view = "all"
        self.load_movies()

    def show_favorites(self):
        self.view_favorites_btn.setChecked(True)
        self.view_all_btn.setChecked(False)
        self.current_view = "favorites"
        self.load_movies()

    def load_movies(self):
        for i in reversed(range(self.movies_layout.count())):
            widget = self.movies_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()

        try:
            genre_filter = self.genre_combo.currentText()
            sort_text = self.sort_combo.currentText()

            sort_mapping = {
                "Рейтинг (по убыванию)": "rating_desc",
                "Рейтинг (по возрастанию)": "rating_asc",
                "Год (новые сначала)": "year_desc",
                "Год (старые сначала)": "year_asc",
                "Название (А-Я)": "title_asc",
                "Название (Я-А)": "title_desc",
                "Длительность (по убыванию)": "duration_desc",
                "Длительность (по возрастанию)": "duration_asc"
            }

            sort_by = sort_mapping.get(sort_text, "rating_desc")

            if self.current_view == "favorites":
                movies = self.db_handler.get_favorite_movies(sort_by)
                view_text = "Избранные фильмы"
            else:
                if genre_filter != "Все жанры":
                    movies = self.db_handler.get_movies_by_genre(genre_filter, sort_by)
                else:
                    movies = self.db_handler.get_all_movies(sort_by)
                view_text = "Все фильмы"

            total_count = self.db_handler.get_movie_count()
            favorites_count = self.db_handler.get_favorites_count()
            shown_count = len(movies)

            sort_display = {
                "rating_desc": "рейтингу (убывание)",
                "rating_asc": "рейтингу (возрастание)",
                "year_desc": "году (новые)",
                "year_asc": "году (старые)",
                "title_asc": "названию (А-Я)",
                "title_desc": "названию (Я-А)",
                "duration_desc": "длительности (дольше)",
                "duration_asc": "длительности (короче)"
            }

            self.info_label.setText(
                f"{view_text} | Всего: {total_count} | Избранных: {favorites_count} | "
                f"Показано: {shown_count} | Жанр: '{genre_filter}' | "
                f"Сортировка: {sort_display.get(sort_by, 'рейтингу')}"
            )

            if not movies:
                no_movies_label = QLabel("Фильмы не найдены")
                no_movies_label.setAlignment(Qt.AlignCenter)
                no_movies_label.setFont(QFont("Arial", 14))
                self.movies_layout.addWidget(no_movies_label)
                return

            for movie in movies:
                movie_dict = dict(movie)
                self.create_movie_button(movie_dict)

        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка загрузки фильмов: {str(e)}")
            print(f"Ошибка: {e}")

    def create_movie_button(self, movie):
        is_favorite = self.db_handler.is_favorite(movie['id'])
        if is_favorite:
            favorite_icon = "❤️ "
        else:
            favorite_icon = ""

        button_text = (f"{favorite_icon}{movie['title']} ({movie['year']}) - Рейтинг: {movie['rating']} - "
                       f"Длительность: {movie['duration']} мин.")

        movie_btn = QPushButton(button_text)
        movie_btn.setFixedHeight(60)
        movie_btn.setFont(QFont("Arial", 10))
        movie_btn.clicked.connect(lambda checked, m=movie: self.show_movie_info(m))
        self.movies_layout.addWidget(movie_btn)

    def show_movie_info(self, movie_data):
        dialog = MovieDialog(movie_data, self.db_handler, self)
        dialog.exec_()


def main():
    app = QApplication(sys.argv)
    window = MovieCatalog()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
