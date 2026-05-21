
import sqlite3
import hashlib
import os
from datetime import datetime


# ==================== МОДЕЛЬ БАЗЫ ДАННЫХ ====================

class Database:
    def __init__(self, db_path="dentistry.db"):
        self.db_path = db_path
        
    def connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_db(self):
        conn = self.connect()
        cursor = conn.cursor()
        
        # Таблица пациентов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                phone TEXT,
                policy TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица услуг
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS services (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                price REAL NOT NULL
            )
        ''')
        
        # Таблица операций
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS operations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT CHECK(type IN ('appointment', 'service', 'payment')),
                patient_id INTEGER,
                service_id INTEGER,
                amount REAL,
                user_id INTEGER,
                status TEXT DEFAULT 'pending',
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
                FOREIGN KEY (service_id) REFERENCES services(id) ON DELETE SET NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            )
        ''')
        
        # Таблица пользователей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT CHECK(role IN ('admin', 'doctor', 'registrar')) DEFAULT 'registrar'
            )
        ''')
        
        # Создание администратора по умолчанию
        admin_hash = hashlib.sha256("admin".encode()).hexdigest()
        cursor.execute('''
            INSERT OR IGNORE INTO users (username, password_hash, role)
            VALUES ('admin', ?, 'admin')
        ''', (admin_hash,))
        
        # Создание тестового врача
        doctor_hash = hashlib.sha256("doctor".encode()).hexdigest()
        cursor.execute('''
            INSERT OR IGNORE INTO users (username, password_hash, role)
            VALUES ('doctor', ?, 'doctor')
        ''', (doctor_hash,))
        
        # Создание тестового регистратора
        registrar_hash = hashlib.sha256("reg".encode()).hexdigest()
        cursor.execute('''
            INSERT OR IGNORE INTO users (username, password_hash, role)
            VALUES ('reg', ?, 'registrar')
        ''', (registrar_hash,))
        
        # Добавление тестовых услуг
        cursor.execute('''
            INSERT OR IGNORE INTO services (name, price)
            VALUES 
                ('Консультация', 1000),
                ('Лечение кариеса', 3500),
                ('Удаление зуба', 2500),
                ('Профессиональная чистка', 3000),
                ('Отбеливание', 8000)
        ''')
        
        conn.commit()
        conn.close()


# ==================== КЛАССЫ МОДЕЛЕЙ ====================

class PatientModel:
    def __init__(self, db):
        self.db = db
        
    def get_all(self):
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM patients ORDER BY full_name')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def add(self, full_name, phone, policy):
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO patients (full_name, phone, policy)
            VALUES (?, ?, ?)
        ''', (full_name, phone, policy))
        conn.commit()
        patient_id = cursor.lastrowid
        conn.close()
        return patient_id
    
    def search(self, query):
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM patients 
            WHERE full_name LIKE ? OR phone LIKE ? OR policy LIKE ?
            ORDER BY full_name
        ''', (f'%{query}%', f'%{query}%', f'%{query}%'))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def delete(self, patient_id):
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM patients WHERE id = ?', (patient_id,))
        conn.commit()
        conn.close()


class ServiceModel:
    def __init__(self, db):
        self.db = db
        
    def get_all(self):
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM services ORDER BY name')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def add(self, name, price):
        conn = self.db.connect()
        cursor = conn.cursor()
        try:
            cursor.execute('INSERT INTO services (name, price) VALUES (?, ?)', (name, price))
            conn.commit()
            service_id = cursor.lastrowid
            conn.close()
            return service_id
        except sqlite3.IntegrityError:
            conn.close()
            return None
    
    def update(self, service_id, name, price):
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('UPDATE services SET name = ?, price = ? WHERE id = ?', (name, price, service_id))
        conn.commit()
        conn.close()
    
    def delete(self, service_id):
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM services WHERE id = ?', (service_id,))
        conn.commit()
        conn.close()


class OperationModel:
    def __init__(self, db):
        self.db = db
        
    def add_appointment(self, patient_id, user_id):
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO operations (type, patient_id, user_id, status)
            VALUES ('appointment', ?, ?, 'pending')
        ''', (patient_id, user_id))
        conn.commit()
        op_id = cursor.lastrowid
        conn.close()
        return op_id
    
    def add_service(self, patient_id, service_id, amount, user_id):
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO operations (type, patient_id, service_id, amount, user_id, status)
            VALUES ('service', ?, ?, ?, ?, 'completed')
        ''', (patient_id, service_id, amount, user_id))
        conn.commit()
        op_id = cursor.lastrowid
        conn.close()
        return op_id
    
    def add_payment(self, patient_id, amount, user_id):
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO operations (type, patient_id, amount, user_id, status)
            VALUES ('payment', ?, ?, ?, 'completed')
        ''', (patient_id, amount, user_id))
        conn.commit()
        op_id = cursor.lastrowid
        conn.close()
        return op_id
    
    def get_all(self):
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT o.*, p.full_name as patient_name, s.name as service_name, u.username as user_name
            FROM operations o
            LEFT JOIN patients p ON o.patient_id = p.id
            LEFT JOIN services s ON o.service_id = s.id
            LEFT JOIN users u ON o.user_id = u.id
            ORDER BY o.timestamp DESC
        ''')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_by_patient(self, patient_id):
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT o.*, s.name as service_name
            FROM operations o
            LEFT JOIN services s ON o.service_id = s.id
            WHERE o.patient_id = ?
            ORDER BY o.timestamp DESC
        ''', (patient_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]


class UserModel:
    def __init__(self, db):
        self.db = db
        
    def authenticate(self, username, password):
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ? AND password_hash = ?', (username, password_hash))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_all(self):
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('SELECT id, username, role FROM users')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def add(self, username, password, role):
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        conn = self.db.connect()
        cursor = conn.cursor()
        try:
            cursor.execute('INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)', 
                          (username, password_hash, role))
            conn.commit()
            success = True
        except sqlite3.IntegrityError:
            success = False
        conn.close()
        return success
    
    def delete(self, user_id):
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM users WHERE id = ? AND username != "admin"', (user_id,))
        conn.commit()
        conn.close()
    
    def change_password(self, user_id, new_password):
        password_hash = hashlib.sha256(new_password.encode()).hexdigest()
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET password_hash = ? WHERE id = ?', (password_hash, user_id))
        conn.commit()
        conn.close()


# ==================== КОНСОЛЬНЫЙ ИНТЕРФЕЙС ====================

def clear_screen():
    """Очистка экрана консоли"""
    os.system('cls' if os.name == 'nt' else 'clear')


def print_header(title):
    """Печать заголовка"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def print_table(data, headers):
    """Печать таблицы"""
    if not data:
        print("  Нет данных")
        return
    
    # Определяем ширину колонок
    col_widths = []
    for i, header in enumerate(headers):
        max_len = len(header)
        for row in data:
            val = str(row.get(header, '')) if isinstance(row, dict) else str(row[i]) if i < len(row) else ''
            max_len = max(max_len, len(val))
        col_widths.append(min(max_len, 30))
    
    # Печать заголовка
    print("  " + "+".join("-" * w for w in col_widths))
    print("  " + "|".join(f"{headers[i]:<{col_widths[i]}}" for i in range(len(headers))))
    print("  " + "+".join("-" * w for w in col_widths))
    
    # Печать строк
    for row in data:
        if isinstance(row, dict):
            row_data = [str(row.get(h, ''))[:30] for h in headers]
        else:
            row_data = [str(val)[:30] for val in row]
        print("  " + "|".join(f"{row_data[i]:<{col_widths[i]}}" for i in range(len(headers))))
    
    print("  " + "+".join("-" * w for w in col_widths))


def print_menu(title, items):
    """Печать меню"""
    print_header(title)
    for key, value in items.items():
        print(f"  {key}. {value}")
    print("  " + "-" * 40)


# ==================== ОСНОВНОЕ ПРИЛОЖЕНИЕ ====================

class StomatologyApp:
    def __init__(self):
        self.db = Database()
        self.db.init_db()
        self.user_model = UserModel(self.db)
        self.patient_model = PatientModel(self.db)
        self.service_model = ServiceModel(self.db)
        self.operation_model = OperationModel(self.db)
        self.current_user = None
        
    def login(self):
        """Авторизация пользователя"""
        clear_screen()
        print_header("АВТОРИЗАЦИЯ")
        print("\n  АС «Стоматология»")
        print("  Тестовые учётные записи:")
        print("    admin / admin - Администратор")
        print("    doctor / doctor - Врач-кассир")
        print("    reg / reg - Регистратор")
        print()
        
        username = input("  Логин: ").strip()
        password = input("  Пароль: ").strip()
        
        if not username or not password:
            print("\n  [!] Ошибка: Введите логин и пароль")
            input("\n  Нажмите Enter для продолжения...")
            return False
            
        user = self.user_model.authenticate(username, password)
        if user:
            self.current_user = user
            print(f"\n  [✓] Добро пожаловать, {user['username']}!")
            input("\n  Нажмите Enter для продолжения...")
            return True
        else:
            print("\n  [!] Ошибка: Неверный логин или пароль")
            input("\n  Нажмите Enter для продолжения...")
            return False
    
    def change_password(self):
        """Смена пароля"""
        clear_screen()
        print_header("СМЕНА ПАРОЛЯ")
        
        old_pass = input("  Старый пароль: ")
        new_pass = input("  Новый пароль: ")
        confirm_pass = input("  Подтвердите пароль: ")
        
        # Проверка старого пароля
        password_hash = hashlib.sha256(old_pass.encode()).hexdigest()
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM users WHERE id = ? AND password_hash = ?', 
                      (self.current_user['id'], password_hash))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            print("\n  [!] Неверный старый пароль")
            input("\n  Нажмите Enter для продолжения...")
            return
        
        if new_pass != confirm_pass:
            print("\n  [!] Пароли не совпадают")
            input("\n  Нажмите Enter для продолжения...")
            return
        
        if len(new_pass) < 3:
            print("\n  [!] Пароль должен быть не менее 3 символов")
            input("\n  Нажмите Enter для продолжения...")
            return
        
        self.user_model.change_password(self.current_user['id'], new_pass)
        print("\n  [✓] Пароль успешно изменён!")
        input("\n  Нажмите Enter для продолжения...")
    
    # ---------- Функции регистратора ----------
    def add_patient(self):
        """Добавление нового пациента"""
        clear_screen()
        print_header("ДОБАВЛЕНИЕ ПАЦИЕНТА")
        
        full_name = input("  ФИО пациента: ").strip()
        phone = input("  Телефон: ").strip()
        policy = input("  Номер полиса: ").strip()
        
        if not full_name:
            print("\n  [!] Ошибка: ФИО обязательно")
            input("\n  Нажмите Enter для продолжения...")
            return
        
        patient_id = self.patient_model.add(full_name, phone, policy)
        print(f"\n  [✓] Пациент добавлен! ID: {patient_id}")
        input("\n  Нажмите Enter для продолжения...")
    
    def list_patients(self):
        """Просмотр списка пациентов"""
        clear_screen()
        print_header("СПИСОК ПАЦИЕНТОВ")
        
        patients = self.patient_model.get_all()
        if patients:
            headers = ['id', 'full_name', 'phone', 'policy']
            print_table(patients, headers)
        else:
            print("  Нет пациентов")
        
        input("\n  Нажмите Enter для продолжения...")
    
    def search_patients(self):
        """Поиск пациентов"""
        clear_screen()
        print_header("ПОИСК ПАЦИЕНТОВ")
        
        query = input("  Введите ФИО, телефон или полис: ").strip()
        if not query:
            return
        
        patients = self.patient_model.search(query)
        if patients:
            headers = ['id', 'full_name', 'phone', 'policy']
            print_table(patients, headers)
        else:
            print("  Ничего не найдено")
        
        input("\n  Нажмите Enter для продолжения...")
    
    def appointment(self):
        """Запись на приём"""
        clear_screen()
        print_header("ЗАПИСЬ НА ПРИЁМ")
        
        # Выбор пациента
        patients = self.patient_model.get_all()
        if not patients:
            print("  Сначала добавьте пациента!")
            input("\n  Нажмите Enter для продолжения...")
            return
        
        print("\n  Пациенты:")
        for p in patients:
            print(f"    {p['id']}. {p['full_name']} ({p['phone']})")
        
        try:
            patient_id = int(input("\n  Выберите ID пациента: "))
        except ValueError:
            print("\n  [!] Неверный ввод")
            input("\n  Нажмите Enter для продолжения...")
            return
        
        # Проверка существования пациента
        patient_exists = any(p['id'] == patient_id for p in patients)
        if not patient_exists:
            print("\n  [!] Пациент не найден")
            input("\n  Нажмите Enter для продолжения...")
            return
        
        self.operation_model.add_appointment(patient_id, self.current_user['id'])
        print(f"\n  [✓] Пациент записан на приём!")
        input("\n  Нажмите Enter для продолжения...")
    
    # ---------- Функции врача-кассира ----------
    def list_services(self):
        """Просмотр услуг и цен"""
        clear_screen()
        print_header("УСЛУГИ И ЦЕНЫ")
        
        services = self.service_model.get_all()
        if services:
            headers = ['id', 'name', 'price']
            print_table(services, headers)
        else:
            print("  Нет услуг")
        
        input("\n  Нажмите Enter для продолжения...")
    
    def provide_service(self):
        """Оказание услуги"""
        clear_screen()
        print_header("ОКАЗАНИЕ УСЛУГИ")
        
        # Выбор пациента
        patients = self.patient_model.get_all()
        if not patients:
            print("  Сначала добавьте пациента!")
            input("\n  Нажмите Enter для продолжения...")
            return
        
        print("\n  Пациенты:")
        for p in patients:
            print(f"    {p['id']}. {p['full_name']} ({p['phone']})")
        
        try:
            patient_id = int(input("\n  Выберите ID пациента: "))
        except ValueError:
            print("\n  [!] Неверный ввод")
            input("\n  Нажмите Enter для продолжения...")
            return
        
        patient_exists = any(p['id'] == patient_id for p in patients)
        if not patient_exists:
            print("\n  [!] Пациент не найден")
            input("\n  Нажмите Enter для продолжения...")
            return
        
        # Выбор услуги
        services = self.service_model.get_all()
        if not services:
            print("\n  Сначала добавьте услуги!")
            input("\n  Нажмите Enter для продолжения...")
            return
        
        print("\n  Услуги:")
        for s in services:
            print(f"    {s['id']}. {s['name']} - {s['price']} ₽")
        
        try:
            service_id = int(input("\n  Выберите ID услуги: "))
        except ValueError:
            print("\n  [!] Неверный ввод")
            input("\n  Нажмите Enter для продолжения...")
            return
        
        service = next((s for s in services if s['id'] == service_id), None)
        if not service:
            print("\n  [!] Услуга не найдена")
            input("\n  Нажмите Enter для продолжения...")
            return
        
        amount = service['price']
        
        # Сохранение
        self.operation_model.add_service(patient_id, service_id, amount, self.current_user['id'])
        self.operation_model.add_payment(patient_id, amount, self.current_user['id'])
        
        print(f"\n  [✓] Услуга оказана!")
        print(f"  Сумма к оплате: {amount} ₽")
        input("\n  Нажмите Enter для продолжения...")
    
    # ---------- Функции отчётности ----------
    def view_operations(self):
        """Просмотр журнала операций"""
        clear_screen()
        print_header("ЖУРНАЛ ОПЕРАЦИЙ")
        
        operations = self.operation_model.get_all()
        if operations:
            headers = ['id', 'type', 'patient_name', 'service_name', 'amount', 'timestamp']
            type_names = {'appointment': 'Запись', 'service': 'Услуга', 'payment': 'Оплата'}
            for op in operations:
                op['type'] = type_names.get(op['type'], op['type'])
            print_table(operations, headers)
        else:
            print("  Нет операций")
        
        input("\n  Нажмите Enter для продолжения...")
    
    def view_revenue(self):
        """Просмотр выручки"""
        clear_screen()
        print_header("ФИНАНСОВЫЙ ОТЧЁТ")
        
        operations = self.operation_model.get_all()
        payments = [op for op in operations if op['type'] == 'payment']
        
        total = sum(op['amount'] for op in payments)
        count = len(payments)
        
        print(f"\n  Всего оплат: {count}")
        print(f"  Общая сумма: {total} ₽")
        
        if payments:
            print("\n  Последние операции:")
            for op in payments[:10]:
                print(f"    - {op['timestamp']}: {op.get('patient_name', '-')} - {op['amount']} ₽")
        
        input("\n  Нажмите Enter для продолжения...")
    
    # ---------- Функции администратора ----------
    def manage_services(self):
        """Управление услугами"""
        while True:
            clear_screen()
            print_header("УПРАВЛЕНИЕ УСЛУГАМИ")
            
            services = self.service_model.get_all()
            if services:
                print("\n  Текущие услуги:")
                for s in services:
                    print(f"    {s['id']}. {s['name']} - {s['price']} ₽")
            else:
                print("\n  Нет услуг")
            
            print("\n  1. Добавить услугу")
            print("  2. Редактировать услугу")
            print("  3. Удалить услугу")
            print("  4. Назад")
            
            choice = input("\n  Выберите действие: ").strip()
            
            if choice == '1':
                name = input("  Название услуги: ").strip()
                try:
                    price = float(input("  Цена (₽): "))
                except ValueError:
                    print("\n  [!] Неверная цена")
                    input("  Нажмите Enter...")
                    continue
                
                if name:
                    result = self.service_model.add(name, price)
                    if result:
                        print(f"\n  [✓] Услуга '{name}' добавлена!")
                    else:
                        print("\n  [!] Услуга с таким названием уже существует")
                    input("  Нажмите Enter...")
            
            elif choice == '2':
                try:
                    service_id = int(input("  ID услуги: "))
                    service = next((s for s in services if s['id'] == service_id), None)
                    if service:
                        new_name = input(f"  Новое название ({service['name']}): ").strip()
                        try:
                            new_price = float(input(f"  Новая цена ({service['price']} ₽): "))
                        except ValueError:
                            new_price = service['price']
                        
                        if new_name:
                            self.service_model.update(service_id, new_name, new_price)
                        else:
                            self.service_model.update(service_id, service['name'], new_price)
                        print("\n  [✓] Услуга обновлена!")
                    else:
                        print("\n  [!] Услуга не найдена")
                except ValueError:
                    print("\n  [!] Неверный ID")
                input("  Нажмите Enter...")
            
            elif choice == '3':
                try:
                    service_id = int(input("  ID услуги: "))
                    confirm = input(f"  Удалить услугу {service_id}? (y/n): ")
                    if confirm.lower() == 'y':
                        self.service_model.delete(service_id)
                        print("\n  [✓] Услуга удалена!")
                except ValueError:
                    print("\n  [!] Неверный ID")
                input("  Нажмите Enter...")
            
            elif choice == '4':
                break
    
    def manage_users(self):
        """Управление пользователями"""
        while True:
            clear_screen()
            print_header("УПРАВЛЕНИЕ ПОЛЬЗОВАТЕЛЯМИ")
            
            users = self.user_model.get_all()
            if users:
                print("\n  Пользователи:")
                role_names = {'admin': 'Админ', 'doctor': 'Врач', 'registrar': 'Регистратор'}
                for u in users:
                    print(f"    {u['id']}. {u['username']} - {role_names.get(u['role'], u['role'])}")
            else:
                print("\n  Нет пользователей")
            
            print("\n  1. Добавить пользователя")
            print("  2. Удалить пользователя")
            print("  3. Назад")
            
            choice = input("\n  Выберите действие: ").strip()
            
            if choice == '1':
                username = input("  Логин: ").strip()
                password = input("  Пароль: ").strip()
                print("  Роли: admin, doctor, registrar")
                role = input("  Роль: ").strip()
                
                if role not in ['admin', 'doctor', 'registrar']:
                    print("\n  [!] Неверная роль")
                elif username and password:
                    if self.user_model.add(username, password, role):
                        print(f"\n  [✓] Пользователь '{username}' добавлен!")
                    else:
                        print("\n  [!] Пользователь с таким логином уже существует")
                input("  Нажмите Enter...")
            
            elif choice == '2':
                try:
                    user_id = int(input("  ID пользователя: "))
                    user = next((u for u in users if u['id'] == user_id), None)
                    if user and user['username'] == 'admin':
                        print("\n  [!] Нельзя удалить администратора")
                    elif user:
                        confirm = input(f"  Удалить пользователя {user['username']}? (y/n): ")
                        if confirm.lower() == 'y':
                            self.user_model.delete(user_id)
                            print("\n  [✓] Пользователь удалён!")
                    else:
                        print("\n  [!] Пользователь не найден")
                except ValueError:
                    print("\n  [!] Неверный ID")
                input("  Нажмите Enter...")
            
            elif choice == '3':
                break
    
    # ---------- Главное меню ----------
    def run_registrar_menu(self):
        """Меню регистратора"""
        while True:
            clear_screen()
            print_menu(f"ГЛАВНОЕ МЕНЮ - Регистратор ({self.current_user['username']})", {
                '1': 'Добавить пациента',
                '2': 'Список пациентов',
                '3': 'Поиск пациентов',
                '4': 'Запись на приём',
                '5': 'Просмотр услуг',
                '6': 'Просмотр операций',
                '7': 'Сменить пароль',
                '0': 'Выход'
            })
            
            choice = input("  Выберите действие: ").strip()
            
            if choice == '1':
                self.add_patient()
            elif choice == '2':
                self.list_patients()
            elif choice == '3':
                self.search_patients()
            elif choice == '4':
                self.appointment()
            elif choice == '5':
                self.list_services()
            elif choice == '6':
                self.view_operations()
            elif choice == '7':
                self.change_password()
            elif choice == '0':
                self.current_user = None
                break
            else:
                print("\n  [!] Неверный выбор")
                input("  Нажмите Enter...")
    
    def run_doctor_menu(self):
        """Меню врача-кассира"""
        while True:
            clear_screen()
            print_menu(f"ГЛАВНОЕ МЕНЮ - Врач-кассир ({self.current_user['username']})", {
                '1': 'Оказать услугу',
                '2': 'Список пациентов',
                '3': 'Просмотр услуг',
                '4': 'Журнал операций',
                '5': 'Финансовый отчёт',
                '6': 'Сменить пароль',
                '0': 'Выход'
            })
            
            choice = input("  Выберите действие: ").strip()
            
            if choice == '1':
                self.provide_service()
            elif choice == '2':
                self.list_patients()
            elif choice == '3':
                self.list_services()
            elif choice == '4':
                self.view_operations()
            elif choice == '5':
                self.view_revenue()
            elif choice == '6':
                self.change_password()
            elif choice == '0':
                self.current_user = None
                break
            else:
                print("\n  [!] Неверный выбор")
                input("  Нажмите Enter...")
    
    def run_admin_menu(self):
        """Меню администратора"""
        while True:
            clear_screen()
            print_menu(f"ГЛАВНОЕ МЕНЮ - Администратор ({self.current_user['username']})", {
                '1': 'Управление услугами',
                '2': 'Управление пользователями',
                '3': 'Список пациентов',
                '4': 'Журнал операций',
                '5': 'Финансовый отчёт',
                '6': 'Сменить пароль',
                '0': 'Выход'
            })
            
            choice = input("  Выберите действие: ").strip()
            
            if choice == '1':
                self.manage_services()
            elif choice == '2':
                self.manage_users()
            elif choice == '3':
                self.list_patients()
            elif choice == '4':
                self.view_operations()
            elif choice == '5':
                self.view_revenue()
            elif choice == '6':
                self.change_password()
            elif choice == '0':
                self.current_user = None
                break
            else:
                print("\n  [!] Неверный выбор")
                input("  Нажмите Enter...")
    
    def run(self):
        """Запуск приложения"""
        while True:
            if not self.current_user:
                if not self.login():
                    continue
            
            if self.current_user['role'] == 'admin':
                self.run_admin_menu()
            elif self.current_user['role'] == 'doctor':
                self.run_doctor_menu()
            elif self.current_user['role'] == 'registrar':
                self.run_registrar_menu()


# ==================== ЗАПУСК ====================

if __name__ == "__main__":
    app = StomatologyApp()
    app.run()
