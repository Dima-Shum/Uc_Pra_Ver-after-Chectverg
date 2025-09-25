import requests
import json
from typing import Optional, List, Dict, Any

import psycopg2.extensions
import sys
from PyQt5.QtWidgets import QDialog, QVBoxLayout, QFormLayout, QLineEdit, QSpinBox, QComboBox, QDialogButtonBox, \
    QMessageBox
from PyQt5 import QtCore, QtWidgets
import psycopg2
from psycopg2 import sql
import os

from App import Ui_MonitoringSystem

os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = r'C:\Users\Студент.44-9\AppData\Local\Programs\Python\Python312\Lib\site-packages\PyQt5\Qt5\plugins'


class MyApp(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.ui = Ui_MonitoringSystem()
        self.ui.setupUi(self)
        self.load_students()
        self.Student_Stat()
        self.ui.DelStudentBtn.clicked.connect(self.delete_student)
        self.ui.AddStudentBtn.clicked.connect(self.show_addOrEdit_student_dialog)
        self.ui.FindStudentBtn.clicked.connect(self.Search_student)

        self.ui.FiltrByGroup.currentIndexChanged.connect(self.FiltByGroup_Student)
        self.ui.FiltrByScience.currentIndexChanged.connect(self.FiltrByScience_Student)

        self.load_groups_into_combo(self.ui.FiltrByGroup)
        self.load_sciences_into_combo(self.ui.FiltrByScience)

    def get_connection(self):
        try:
            conn = psycopg2.connect(
                host='localhost',
                port=5432,
                dbname='ShumovDdb',
                user='postgres',
                password='1234',
                client_encoding='UTF8'
            )
            return conn
        except Exception as e:
            QMessageBox.critical(self, "Ошибка подключения", f"Не удалось подключиться к базе данных: {str(e)}")
            return None

    def load_students(self):
        try:
            conn = self.get_connection()
            if conn is None:
                return

            cursor = conn.cursor()
            cursor.execute('''
                SELECT 
                    s.ID, 
                    s.FIO, 
                    g.Group_name, 
                    c.Curs_name,   
                    sc.Science_name 
                FROM Students s
                LEFT JOIN Groups g ON s.Group_id = g.ID
                LEFT JOIN Curs c ON s.Curs_id = c.ID
                LEFT JOIN Science sc ON s.Science_id = sc.ID
                ORDER BY s.ID
            ''')

            rows = cursor.fetchall()
            cursor.close()
            conn.close()

            self.ui.TableStudent.setRowCount(0)
            self.ui.TableStudent.setRowCount(len(rows))

            for row_idx, row_data in enumerate(rows):
                for col_idx, value in enumerate(row_data):
                    item = QtWidgets.QTableWidgetItem(str(value))
                    self.ui.TableStudent.setItem(row_idx, col_idx, item)

        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить данные: {str(e)}")

    def show_addOrEdit_student_dialog(self):
        dialog = QDialog(self)
        dialog.setStyleSheet("""
            QDialog {
                background-color: white;
            }
            QLabel {
                color: #2d3844;
                font-weight: bold;
            }
            QLineEdit, QComboBox, QSpinBox {
                background-color: white;
                color: #2d3844;
                border: 2px solid #6a5acd;
                border-radius: 5px;
                padding: 8px;
                font-size: 14px;
            }
            QComboBox::drop-down {
                border: none;
                background-color: #6a5acd;
            }
            QComboBox::down-arrow {
                color: white;
            }
            QSpinBox::up-button, QSpinBox::down-button {
                background-color: #6a5acd;
                border: none;
                border-radius: 2px;
            }
            QSpinBox::up-arrow, QSpinBox::down-arrow {
                color: white;
            }
            QPushButton {
                background-color: #6a5acd;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 10px 15px;
                font-weight: bold;
                font-size: 14px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #5a4abc;
            }
            QPushButton:pressed {
                background-color: #4a3aac;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        dialog.setWindowTitle("Добавить нового студента")
        dialog.setFixedSize(400, 300)

        layout = QVBoxLayout()
        form_layout = QFormLayout()

        FIO_edit = QLineEdit()
        Group_edit = QComboBox()
        Curs_edit = QSpinBox()
        Curs_edit.setRange(1, 4)
        Science_edit = QComboBox()

        form_layout.addRow("ФИО студента:", FIO_edit)
        form_layout.addRow("Группа:", Group_edit)
        form_layout.addRow("Курс:", Curs_edit)
        form_layout.addRow("Научное направление:", Science_edit)

        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)

        button_box.accepted.connect(lambda: self.add_student(
            dialog, FIO_edit.text(), Group_edit.currentData(),
            Curs_edit.value(), Science_edit.currentData()
        ))
        button_box.rejected.connect(dialog.reject)

        layout.addLayout(form_layout)
        layout.addWidget(button_box)
        dialog.setLayout(layout)

        self.load_groups_into_combo(Group_edit)
        self.load_sciences_into_combo(Science_edit)

        dialog.exec_()

    def add_student(self, dialog, FIO, group_id, curs_id, science_id):
        if not FIO:
            QMessageBox.warning(dialog, "Ошибка", "Введите ФИО студента.")
            return

        try:
            conn = self.get_connection()
            if conn is None:
                return

            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO Students (FIO, Group_id, Curs_id, Science_id) VALUES (%s, %s, %s, %s) RETURNING ID",
                (FIO, group_id, curs_id, science_id)
            )
            conn.commit()
            cursor.close()
            conn.close()

            QMessageBox.information(dialog, "Успех", "Студент успешно добавлен")
            dialog.accept()
            self.load_students()
            self.Student_Stat()

        except Exception as e:
            QMessageBox.critical(dialog, "Ошибка", f"Не удалось добавить студента: {str(e)}")

    def delete_student(self):
        selected_row = self.ui.TableStudent.currentRow()
        if selected_row == -1:
            QMessageBox.warning(self, "Ошибка", "Выберите профиль для удаления")
            return

        ID = self.ui.TableStudent.item(selected_row, 0).text()

        reply = QMessageBox.question(
            self, 'Подтверждение',
            'Вы уверены, что хотите удалить профиль этого студента?',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            try:
                conn = self.get_connection()
                if conn is None:
                    return

                cursor = conn.cursor()
                cursor.execute("DELETE FROM Students WHERE id = %s", (ID,))
                conn.commit()
                cursor.close()
                conn.close()
                self.load_students()
                self.Student_Stat()
                QMessageBox.information(self, "Успех", "Студент успешно удален")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить профиль студента: {str(e)}")

    def load_groups_into_combo(self, combo_box):
        try:
            conn = self.get_connection()
            if conn is None:
                return

            cursor = conn.cursor()
            cursor.execute("SELECT ID, Group_name FROM Groups ORDER BY Group_name")
            groups = cursor.fetchall()
            cursor.close()
            conn.close()

            combo_box.clear()

            for group_id, group_name in groups:
                combo_box.addItem(group_name, group_id)

            if combo_box == self.ui.FiltrByGroup:
                self.ui.FiltrByGroup.clear()
                self.ui.FiltrByGroup.addItem("-- Все группы --", None)
                for group_id, group_name in groups:
                    self.ui.FiltrByGroup.addItem(group_name, group_id)

        except Exception as e:
            print(f"Ошибка загрузки групп: {e}")

    def load_sciences_into_combo(self, combo_box):
        try:
            conn = self.get_connection()
            if conn is None:
                return

            cursor = conn.cursor()
            cursor.execute("SELECT ID, Science_name FROM Science ORDER BY Science_name")
            sciences = cursor.fetchall()
            cursor.close()
            conn.close()

            combo_box.clear()

            for science_id, science_name in sciences:
                combo_box.addItem(science_name, science_id)

            if combo_box == self.ui.FiltrByScience:
                self.ui.FiltrByScience.clear()
                self.ui.FiltrByScience.addItem("-- Все направления --", None)
                for science_id, science_name in sciences:
                    self.ui.FiltrByScience.addItem(science_name, science_id)

        except Exception as e:
            print(f"Ошибка загрузки направлений: {e}")

    def Student_Stat(self):
        try:
            conn = self.get_connection()
            if conn is None:
                return

            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(ID) FROM Students")
            Student_count = cursor.fetchone()
            cursor.close()
            conn.close()

            self.ui.TotalStudentStat.setStyleSheet("color: white;")
            self.ui.TotalStudentStat.setText(f"Всего студентов: {Student_count[0]}")
        except Exception as e:
            print(f"Ошибка загрузки статистики: {e}")

    def Search_student(self):
        search_text = self.ui.FindStudentLine.text().strip()

        if not search_text:
            self.load_students()
            return

        try:
            conn = self.get_connection()
            if conn is None:
                return

            cursor = conn.cursor()
            cursor.execute('''
                SELECT 
                    s.ID, 
                    s.FIO, 
                    g.Group_name, 
                    c.Curs_name,   
                    sc.Science_name 
                FROM Students s
                LEFT JOIN Groups g ON s.Group_id = g.ID
                LEFT JOIN Curs c ON s.Curs_id = c.ID
                LEFT JOIN Science sc ON s.Science_id = sc.ID
                WHERE s.FIO ILIKE %s
                ORDER BY s.ID
            ''', (f"%{search_text}%",))

            rows = cursor.fetchall()
            cursor.close()
            conn.close()

            self.ui.TableStudent.setRowCount(0)
            self.ui.TableStudent.setRowCount(len(rows))

            for row_idx, row_data in enumerate(rows):
                for col_idx, value in enumerate(row_data):
                    item = QtWidgets.QTableWidgetItem(str(value))
                    self.ui.TableStudent.setItem(row_idx, col_idx, item)

        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при поиске: {str(e)}")

    def FiltByGroup_Student(self):
        try:
            group_id = self.ui.FiltrByGroup.currentData()
            conn = self.get_connection()
            if conn is None:
                return

            cursor = conn.cursor()

            if group_id is None:
                cursor.execute('''
                    SELECT 
                        s.ID, 
                        s.FIO, 
                        g.Group_name, 
                        c.Curs_name,   
                        sc.Science_name 
                    FROM Students s
                    LEFT JOIN Groups g ON s.Group_id = g.ID
                    LEFT JOIN Curs c ON s.Curs_id = c.ID
                    LEFT JOIN Science sc ON s.Science_id = sc.ID
                    ORDER BY s.ID
                ''')
            else:
                cursor.execute('''
                    SELECT 
                        s.ID, 
                        s.FIO, 
                        g.Group_name, 
                        c.Curs_name,   
                        sc.Science_name 
                    FROM Students s
                    LEFT JOIN Groups g ON s.Group_id = g.ID
                    LEFT JOIN Curs c ON s.Curs_id = c.ID
                    LEFT JOIN Science sc ON s.Science_id = sc.ID
                    WHERE s.Group_id = %s
                    ORDER BY s.ID
                ''', (group_id,))

            rows = cursor.fetchall()
            cursor.close()
            conn.close()

            self.ui.TableStudent.setRowCount(0)
            self.ui.TableStudent.setRowCount(len(rows))

            for row_idx, row_data in enumerate(rows):
                for col_idx, value in enumerate(row_data):
                    item = QtWidgets.QTableWidgetItem(str(value))
                    self.ui.TableStudent.setItem(row_idx, col_idx, item)

        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при фильтрации по группе: {str(e)}")

    def FiltrByScience_Student(self):
        try:
            science_id = self.ui.FiltrByScience.currentData()
            conn = self.get_connection()
            if conn is None:
                return

            cursor = conn.cursor()
            if science_id is None:
                cursor.execute('''
                    SELECT 
                        s.ID, 
                        s.FIO, 
                        g.Group_name, 
                        c.Curs_name,   
                        sc.Science_name 
                    FROM Students s
                    LEFT JOIN Groups g ON s.Group_id = g.ID
                    LEFT JOIN Curs c ON s.Curs_id = c.ID
                    LEFT JOIN Science sc ON s.Science_id = sc.ID
                    ORDER BY s.ID
                ''')
            else:
                cursor.execute('''
                    SELECT 
                        s.ID, 
                        s.FIO, 
                        g.Group_name, 
                        c.Curs_name,   
                        sc.Science_name 
                    FROM Students s
                    LEFT JOIN Groups g ON s.Group_id = g.ID
                    LEFT JOIN Curs c ON s.Curs_id = c.ID
                    LEFT JOIN Science sc ON s.Science_id = sc.ID
                    WHERE s.Science_id = %s
                    ORDER BY s.ID
                ''', (science_id,))

            rows = cursor.fetchall()
            cursor.close()
            conn.close()

            self.ui.TableStudent.setRowCount(0)
            self.ui.TableStudent.setRowCount(len(rows))

            for row_idx, row_data in enumerate(rows):
                for col_idx, value in enumerate(row_data):
                    item = QtWidgets.QTableWidgetItem(str(value))
                    self.ui.TableStudent.setItem(row_idx, col_idx, item)

        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при фильтрации по направлению: {str(e)}")


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MyApp()
    window.show()
    sys.exit(app.exec_())