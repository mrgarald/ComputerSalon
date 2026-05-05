from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

# ============================================
# МОДЕЛИ ПОЛЬЗОВАТЕЛЕЙ
# ============================================

class User(UserMixin, db.Model):
    """Пользователи системы (сотрудники с доступом)"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(50), nullable=False, default='user')
    full_name = db.Column(db.String(150))
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'


# ============================================
# СПРАВОЧНИКИ
# ============================================

class Category(db.Model):
    """Категории товаров"""
    __tablename__ = 'categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text)
    
    # Связь с товарами
    products = db.relationship('Product', backref='category', lazy=True)
    
    def __repr__(self):
        return f'<Category {self.name}>'


class Product(db.Model):
    """Товары в продаже"""
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    sku = db.Column(db.String(50), unique=True, nullable=False)  # Артикул
    price = db.Column(db.Float, nullable=False)
    purchase_price = db.Column(db.Float)  # Закупочная цена
    quantity = db.Column(db.Integer, default=0)  # Остаток на складе
    min_quantity = db.Column(db.Integer, default=5)  # Минимальный остаток
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'))
    warranty_months = db.Column(db.Integer, default=12)  # Гарантия (мес)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    def __repr__(self):
        return f'<Product {self.name}>'


class Client(db.Model):
    """Клиенты (покупатели и заказчики ремонта)"""
    __tablename__ = 'clients'
    
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(120))
    address = db.Column(db.String(300))
    discount = db.Column(db.Integer, default=0)  # Персональная скидка (%)
    total_purchases = db.Column(db.Float, default=0)  # Общая сумма покупок
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    notes = db.Column(db.Text)
    
    # Связи
    sales = db.relationship('Sale', backref='client', lazy=True)
    repairs = db.relationship('Repair', backref='client', lazy=True)
    
    def __repr__(self):
        return f'<Client {self.full_name}>'


class Employee(db.Model):
    """Сотрудники компании (для справочника и отчётов)"""
    __tablename__ = 'employees'
    
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    position = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    hire_date = db.Column(db.Date)
    salary = db.Column(db.Float)
    is_active = db.Column(db.Boolean, default=True)
    
    def __repr__(self):
        return f'<Employee {self.full_name}>'


# ============================================
# ДОКУМЕНТЫ И ОПЕРАЦИИ
# ============================================

class Sale(db.Model):
    """Документ продажи (чек)"""
    __tablename__ = 'sales'
    
    id = db.Column(db.Integer, primary_key=True)
    sale_number = db.Column(db.String(50), unique=True, nullable=False)
    sale_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=False)
    employee_id = db.Column(db.Integer, db.ForeignKey('employees.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))  # Кто оформил
    
    total_amount = db.Column(db.Float, default=0)  # Сумма без скидки
    discount_amount = db.Column(db.Float, default=0)  # Сумма скидки
    final_amount = db.Column(db.Float, default=0)  # Итоговая сумма
    
    payment_method = db.Column(db.String(50), default='Наличные')  # Наличные/Карта
    status = db.Column(db.String(50), default='Завершена')
    notes = db.Column(db.Text)
    
    # Связи
    items = db.relationship('SaleItem', backref='sale', lazy=True, cascade='all, delete-orphan')
    employee = db.relationship('Employee', backref='sales')
    user = db.relationship('User', backref='sales')
    
    def __repr__(self):
        return f'<Sale {self.sale_number}>'


class SaleItem(db.Model):
    """Строка в чеке продажи"""
    __tablename__ = 'sale_items'
    
    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey('sales.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)  # Цена на момент продажи
    discount = db.Column(db.Float, default=0)  # Скидка на позицию (%)
    total = db.Column(db.Float, nullable=False)  # Итого по строке
    
    product = db.relationship('Product')
    
    def __repr__(self):
        return f'<SaleItem {self.product.name} x {self.quantity}>'


class RepairStatus(db.Model):
    """Статусы ремонта (справочник)"""
    __tablename__ = 'repair_statuses'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    color = db.Column(db.String(20), default='secondary')  # Bootstrap цвет
    description = db.Column(db.String(200))
    order = db.Column(db.Integer, default=0)  # Порядок отображения
    
    repairs = db.relationship('Repair', backref='status', lazy=True)
    
    def __repr__(self):
        return f'<RepairStatus {self.name}>'


class Repair(db.Model):
    """Заказ на ремонт техники"""
    __tablename__ = 'repairs'
    
    id = db.Column(db.Integer, primary_key=True)
    repair_number = db.Column(db.String(50), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=False)
    employee_id = db.Column(db.Integer, db.ForeignKey('employees.id'))  # Мастер
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))  # Кто принял
    
    device_type = db.Column(db.String(100), nullable=False)  # Тип устройства
    device_model = db.Column(db.String(100))  # Модель
    serial_number = db.Column(db.String(100))  # Серийный номер
    issue_description = db.Column(db.Text, nullable=False)  # Описание проблемы
    diagnosis = db.Column(db.Text)  # Диагностика
    work_performed = db.Column(db.Text)  # Выполненные работы
    
    estimated_cost = db.Column(db.Float)  # Предварительная стоимость
    final_cost = db.Column(db.Float)  # Итоговая стоимость
    parts_cost = db.Column(db.Float, default=0)  # Стоимость запчастей
    labor_cost = db.Column(db.Float, default=0)  # Стоимость работы
    
    status_id = db.Column(db.Integer, db.ForeignKey('repair_statuses.id'), default=1)
    warranty_months = db.Column(db.Integer, default=1)  # Гарантия на ремонт
    
    deadline = db.Column(db.Date)  # Планируемая дата готовности
    completed_at = db.Column(db.DateTime)  # Фактическая дата завершения
    issued_at = db.Column(db.DateTime)  # Дата выдачи клиенту
    
    notes = db.Column(db.Text)
    
    employee = db.relationship('Employee', backref='repairs', foreign_keys=[employee_id])
    user = db.relationship('User', backref='repairs', foreign_keys=[user_id])
    
    def __repr__(self):
        return f'<Repair {self.repair_number}>'