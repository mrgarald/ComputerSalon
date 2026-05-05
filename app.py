from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date
import os
import random

from models import db, User, Category, Product, Client, Employee, Sale, SaleItem, Repair, RepairStatus

app = Flask(__name__)

app.config['SECRET_KEY'] = 'your-secret-key-change-this-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///C:/Kyrsovaya/ComputerSalon/database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Пожалуйста, войдите для доступа к этой странице.'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ============================================
# МАРШРУТЫ (ROUTES)
# ============================================

@app.route('/')
def index():
    return render_template('base.html', title='Главная')

@app.route('/dashboard')
@login_required
def dashboard():
    # Статистика для панели управления
    stats = {
        'products_count': Product.query.filter_by(is_active=True).count(),
        'clients_count': Client.query.count(),
        'repairs_active': Repair.query.filter(Repair.status_id.in_([1, 2])).count(),  # Принят, В работе
        'sales_today': Sale.query.filter(
            db.func.date(Sale.sale_date) == date.today()
        ).count()
    }
    return render_template('dashboard.html', title='Панель управления', stats=stats)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            flash(f'Добро пожаловать, {user.full_name or user.username}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Неверное имя пользователя или пароль', 'danger')
    
    return render_template('login.html', title='Вход в систему')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы успешно вышли из системы', 'info')
    return redirect(url_for('index'))

# ============================================
# СОЗДАНИЕ ТАБЛИЦ И ТЕСТОВЫХ ДАННЫХ
# ============================================

def init_db():
    """Инициализация базы данных и заполнение тестовыми данными"""
    with app.app_context():
        # Создание всех таблиц
        db.create_all()
        
        # 1. Создание статусов ремонта
        statuses = [
            (1, 'Принят', 'primary', 'Заказ принят, ожидает диагностики'),
            (2, 'В работе', 'warning', 'Выполняется ремонт'),
            (3, 'Готов', 'success', 'Ремонт завершён, можно забирать'),
            (4, 'Выдан', 'secondary', 'Устройство выдано клиенту'),
            (5, 'Отказ', 'danger', 'Клиент отказался от ремонта'),
        ]
        for s_id, name, color, desc in statuses:
            if not RepairStatus.query.get(s_id):
                status = RepairStatus(id=s_id, name=name, color=color, description=desc, order=s_id)
                db.session.add(status)
        
        # 2. Создание категорий товаров
        categories_data = [
            'Ноутбуки и ПК',
            'Комплектующие',
            'Периферия',
            'Сетевое оборудование',
            'Оргтехника',
            'Расходные материалы',
            'Программное обеспечение',
        ]
        for cat_name in categories_data:
            if not Category.query.filter_by(name=cat_name).first():
                cat = Category(name=cat_name)
                db.session.add(cat)
        db.session.commit()
        
        # 3. Создание товаров
        if Product.query.count() == 0:
            cat_periphery = Category.query.filter_by(name='Периферия').first()
            cat_notebooks = Category.query.filter_by(name='Ноутбуки и ПК').first()
            cat_components = Category.query.filter_by(name='Комплектующие').first()
            
            products_data = [
                ('Мышь Logitech M185', 'M185', 1200, 850, 15, cat_periphery.id, 12),
                ('Клавиатура Defender', 'DEF-KB001', 1800, 1200, 10, cat_periphery.id, 6),
                ('Ноутбук HP 15s', 'HP15-2024', 45990, 38000, 5, cat_notebooks.id, 24),
                ('SSD Kingston 480GB', 'KNG-SSD480', 4500, 3200, 8, cat_components.id, 36),
                ('Монитор Samsung 24"', 'SAM-S24', 15990, 12000, 4, cat_periphery.id, 24),
                ('Кулер для процессора', 'COOL-MAST', 2500, 1700, 12, cat_components.id, 12),
                ('Веб-камера Logitech', 'LOG-CAM', 3500, 2500, 6, cat_periphery.id, 12),
            ]
            for name, sku, price, purch, qty, cat_id, warr in products_data:
                product = Product(
                    name=name, sku=sku, price=price, purchase_price=purch,
                    quantity=qty, category_id=cat_id, warranty_months=warr
                )
                db.session.add(product)
            db.session.commit()
        
        # 4. Создание клиентов
        if Client.query.count() == 0:
            clients_data = [
                ('Иванов Сергей Петрович', '+79031234567', 'ivanov@mail.ru', 5),
                ('Петрова Анна Михайловна', '+79167894567', 'petrova@mail.ru', 3),
                ('Сидоров Алексей Иванович', '+79251239876', 'sidorov@gmail.com', 0),
                ('ООО "ТехноПлюс"', '+74951234567', 'info@techno.ru', 10),
                ('Кузнецов Дмитрий', '+79057778899', 'kuznetsov@yandex.ru', 0),
            ]
            for name, phone, email, disc in clients_data:
                client = Client(full_name=name, phone=phone, email=email, discount=disc)
                db.session.add(client)
            db.session.commit()
        
        # 5. Создание сотрудников
        if Employee.query.count() == 0:
            employees_data = [
                ('Смирнов Александр Викторович', 'Директор', '+79031230001', 'director@salon.ru'),
                ('Морозова Елена Игоревна', 'Менеджер по продажам', '+79031230002', 'sales@salon.ru'),
                ('Волков Денис Андреевич', 'Мастер по ремонту', '+79031230003', 'master1@salon.ru'),
                ('Зайцев Павел Сергеевич', 'Мастер по ремонту', '+79031230004', 'master2@salon.ru'),
                ('Попова Ольга Владимировна', 'Бухгалтер', '+79031230005', 'buh@salon.ru'),
            ]
            for name, pos, phone, email in employees_data:
                emp = Employee(full_name=name, position=pos, phone=phone, email=email, 
                               hire_date=date(2024, 1, 15), salary=50000, is_active=True)
                db.session.add(emp)
            db.session.commit()
        
        # 6. Создание пользователей системы
        if User.query.filter_by(username='admin').first() is None:
            admin = User(username='admin', email='admin@salon.ru', role='admin', 
                        full_name='Администратор', phone='+79031230000')
            admin.set_password('admin123')
            db.session.add(admin)
            
            manager = User(username='manager', email='manager@salon.ru', role='manager',
                          full_name='Елена Морозова', phone='+79031230002')
            manager.set_password('manager123')
            db.session.add(manager)
            
            master = User(username='master', email='master@salon.ru', role='master',
                         full_name='Денис Волков', phone='+79031230003')
            master.set_password('master123')
            db.session.add(master)
            db.session.commit()
        
        print("✅ База данных создана и заполнена тестовыми данными!")
        print("   Логин: admin   Пароль: admin123 (Администратор)")
        print("   Логин: manager Пароль: manager123 (Менеджер)")
        print("   Логин: master  Пароль: master123 (Мастер)")

# ============================================
# ЗАПУСК ПРИЛОЖЕНИЯ
# ============================================

# ============================================
# СПРАВОЧНИК ТОВАРОВ
# ============================================

@app.route('/products')
@login_required
def products():
    """Просмотр списка товаров"""
    all_products = Product.query.order_by(Product.name).all()
    categories = Category.query.order_by(Category.name).all()
    return render_template('products.html', title='Товары', products=all_products, categories=categories)


@app.route('/product/add', methods=['GET', 'POST'])
@login_required
def product_add():
    """Добавление нового товара"""
    if current_user.role not in ['admin', 'manager']:
        flash('Недостаточно прав для добавления товаров', 'danger')
        return redirect(url_for('products'))
    
    categories = Category.query.order_by(Category.name).all()
    
    if request.method == 'POST':
        name = request.form.get('name')
        sku = request.form.get('sku')
        category_id = request.form.get('category_id')
        price = float(request.form.get('price', 0))
        purchase_price = float(request.form.get('purchase_price', 0))
        quantity = int(request.form.get('quantity', 0))
        warranty_months = int(request.form.get('warranty_months', 12))
        description = request.form.get('description', '')
        
        # Проверка уникальности артикула
        existing = Product.query.filter_by(sku=sku).first()
        if existing:
            flash(f'Товар с артикулом {sku} уже существует!', 'danger')
            return render_template('product_form.html', title='Добавить товар', 
                                  categories=categories, product=None)
        
        product = Product(
            name=name, sku=sku, category_id=category_id,
            price=price, purchase_price=purchase_price,
            quantity=quantity, warranty_months=warranty_months,
            description=description
        )
        db.session.add(product)
        db.session.commit()
        
        flash(f'Товар "{name}" успешно добавлен!', 'success')
        return redirect(url_for('products'))
    
    return render_template('product_form.html', title='Добавить товар', 
                          categories=categories, product=None)


@app.route('/product/edit/<int:product_id>', methods=['GET', 'POST'])
@login_required
def product_edit(product_id):
    """Редактирование товара"""
    if current_user.role not in ['admin', 'manager']:
        flash('Недостаточно прав для редактирования товаров', 'danger')
        return redirect(url_for('products'))
    
    product = Product.query.get_or_404(product_id)
    categories = Category.query.order_by(Category.name).all()
    
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.sku = request.form.get('sku')
        product.category_id = request.form.get('category_id')
        product.price = float(request.form.get('price', 0))
        product.purchase_price = float(request.form.get('purchase_price', 0))
        product.quantity = int(request.form.get('quantity', 0))
        product.warranty_months = int(request.form.get('warranty_months', 12))
        product.description = request.form.get('description', '')
        product.is_active = 'is_active' in request.form
        
        db.session.commit()
        flash(f'Товар "{product.name}" успешно обновлён!', 'success')
        return redirect(url_for('products'))
    
    return render_template('product_form.html', title='Редактировать товар',
                          categories=categories, product=product)


@app.route('/product/delete/<int:product_id>')
@login_required
def product_delete(product_id):
    """Удаление товара"""
    if current_user.role not in ['admin', 'manager']:
        flash('Недостаточно прав для удаления товаров', 'danger')
        return redirect(url_for('products'))
    
    product = Product.query.get_or_404(product_id)
    
    # Проверка, есть ли продажи с этим товаром
    sales_with_product = SaleItem.query.filter_by(product_id=product_id).count()
    if sales_with_product > 0:
        flash(f'Невозможно удалить товар "{product.name}": есть {sales_with_product} продаж(и)', 'danger')
    else:
        name = product.name
        db.session.delete(product)
        db.session.commit()
        flash(f'Товар "{name}" удалён!', 'success')
    
    return redirect(url_for('products'))

# ============================================
# СПРАВОЧНИК КЛИЕНТОВ
# ============================================

@app.route('/clients')
@login_required
def clients():
    """Просмотр списка клиентов"""
    all_clients = Client.query.order_by(Client.full_name).all()
    return render_template('clients.html', title='Клиенты', clients=all_clients)


@app.route('/client/add', methods=['GET', 'POST'])
@login_required
def client_add():
    """Добавление нового клиента"""
    if current_user.role not in ['admin', 'manager']:
        flash('Недостаточно прав для добавления клиентов', 'danger')
        return redirect(url_for('clients'))
    
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        phone = request.form.get('phone')
        email = request.form.get('email')
        address = request.form.get('address')
        discount = int(request.form.get('discount', 0))
        notes = request.form.get('notes', '')
        
        # Проверка уникальности телефона
        existing = Client.query.filter_by(phone=phone).first()
        if existing:
            flash(f'Клиент с телефоном {phone} уже существует!', 'danger')
            return render_template('client_form.html', title='Добавить клиента', client=None)
        
        client = Client(
            full_name=full_name, phone=phone, email=email,
            address=address, discount=discount, notes=notes
        )
        db.session.add(client)
        db.session.commit()
        
        flash(f'Клиент "{full_name}" успешно добавлен!', 'success')
        return redirect(url_for('clients'))
    
    return render_template('client_form.html', title='Добавить клиента', client=None)


@app.route('/client/edit/<int:client_id>', methods=['GET', 'POST'])
@login_required
def client_edit(client_id):
    """Редактирование клиента"""
    if current_user.role not in ['admin', 'manager']:
        flash('Недостаточно прав для редактирования клиентов', 'danger')
        return redirect(url_for('clients'))
    
    client = Client.query.get_or_404(client_id)
    
    if request.method == 'POST':
        client.full_name = request.form.get('full_name')
        client.phone = request.form.get('phone')
        client.email = request.form.get('email')
        client.address = request.form.get('address')
        client.discount = int(request.form.get('discount', 0))
        client.notes = request.form.get('notes', '')
        
        db.session.commit()
        flash(f'Клиент "{client.full_name}" успешно обновлён!', 'success')
        return redirect(url_for('clients'))
    
    return render_template('client_form.html', title='Редактировать клиента', client=client)


@app.route('/client/delete/<int:client_id>')
@login_required
def client_delete(client_id):
    """Удаление клиента"""
    if current_user.role not in ['admin']:
        flash('Только администратор может удалять клиентов', 'danger')
        return redirect(url_for('clients'))
    
    client = Client.query.get_or_404(client_id)
    
    # Проверка, есть ли продажи или ремонты у клиента
    sales_count = Sale.query.filter_by(client_id=client_id).count()
    repairs_count = Repair.query.filter_by(client_id=client_id).count()
    
    if sales_count > 0 or repairs_count > 0:
        flash(f'Невозможно удалить клиента "{client.full_name}": есть {sales_count} продаж(и) и {repairs_count} ремонтов(а)', 'danger')
    else:
        name = client.full_name
        db.session.delete(client)
        db.session.commit()
        flash(f'Клиент "{name}" удалён!', 'success')
    
    return redirect(url_for('clients'))

# ============================================
# СПРАВОЧНИК СОТРУДНИКОВ
# ============================================

@app.route('/employees')
@login_required
def employees():
    """Просмотр списка сотрудников"""
    all_employees = Employee.query.order_by(Employee.full_name).all()
    return render_template('employees.html', title='Сотрудники', employees=all_employees)


@app.route('/employee/add', methods=['GET', 'POST'])
@login_required
def employee_add():
    """Добавление нового сотрудника"""
    if current_user.role != 'admin':
        flash('Только администратор может добавлять сотрудников', 'danger')
        return redirect(url_for('employees'))
    
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        position = request.form.get('position')
        phone = request.form.get('phone')
        email = request.form.get('email')
        hire_date_str = request.form.get('hire_date')
        salary = float(request.form.get('salary', 0))
        
        hire_date = None
        if hire_date_str:
            hire_date = datetime.strptime(hire_date_str, '%Y-%m-%d').date()
        
        employee = Employee(
            full_name=full_name, position=position, phone=phone,
            email=email, hire_date=hire_date, salary=salary, is_active=True
        )
        db.session.add(employee)
        db.session.commit()
        
        flash(f'Сотрудник "{full_name}" успешно добавлен!', 'success')
        return redirect(url_for('employees'))
    
    return render_template('employee_form.html', title='Добавить сотрудника', employee=None)


@app.route('/employee/edit/<int:employee_id>', methods=['GET', 'POST'])
@login_required
def employee_edit(employee_id):
    """Редактирование сотрудника"""
    if current_user.role != 'admin':
        flash('Только администратор может редактировать сотрудников', 'danger')
        return redirect(url_for('employees'))
    
    employee = Employee.query.get_or_404(employee_id)
    
    if request.method == 'POST':
        employee.full_name = request.form.get('full_name')
        employee.position = request.form.get('position')
        employee.phone = request.form.get('phone')
        employee.email = request.form.get('email')
        employee.salary = float(request.form.get('salary', 0))
        employee.is_active = 'is_active' in request.form
        
        hire_date_str = request.form.get('hire_date')
        if hire_date_str:
            employee.hire_date = datetime.strptime(hire_date_str, '%Y-%m-%d').date()
        
        db.session.commit()
        flash(f'Сотрудник "{employee.full_name}" успешно обновлён!', 'success')
        return redirect(url_for('employees'))
    
    return render_template('employee_form.html', title='Редактировать сотрудника', employee=employee)


@app.route('/employee/delete/<int:employee_id>')
@login_required
def employee_delete(employee_id):
    """Удаление сотрудника"""
    if current_user.role != 'admin':
        flash('Только администратор может удалять сотрудников', 'danger')
        return redirect(url_for('employees'))
    
    employee = Employee.query.get_or_404(employee_id)
    
    # Проверка, есть ли продажи или ремонты у сотрудника
    sales_count = Sale.query.filter_by(employee_id=employee_id).count()
    repairs_count = Repair.query.filter_by(employee_id=employee_id).count()
    
    if sales_count > 0 or repairs_count > 0:
        flash(f'Невозможно удалить сотрудника "{employee.full_name}": есть {sales_count} продаж(и) и {repairs_count} ремонтов(а)', 'danger')
    else:
        name = employee.full_name
        db.session.delete(employee)
        db.session.commit()
        flash(f'Сотрудник "{name}" удалён!', 'success')
    
    return redirect(url_for('employees'))

# ============================================
# МОДУЛЬ ПРОДАЖ
# ============================================

@app.route('/sales')
@login_required
def sales():
    """Просмотр списка продаж (чеков)"""
    all_sales = Sale.query.order_by(Sale.sale_date.desc()).all()
    return render_template('sales.html', title='Продажи', sales=all_sales)


@app.route('/sale/add', methods=['GET', 'POST'])
@login_required
def sale_add():
    """Оформление новой продажи"""
    if current_user.role not in ['admin', 'manager']:
        flash('Недостаточно прав для оформления продаж', 'danger')
        return redirect(url_for('sales'))
    
    clients = Client.query.order_by(Client.full_name).all()
    employees = Employee.query.filter_by(is_active=True).order_by(Employee.full_name).all()
    products = Product.query.filter_by(is_active=True).filter(Product.quantity > 0).order_by(Product.name).all()
    
    if request.method == 'POST':
        client_id = request.form.get('client_id')
        employee_id = request.form.get('employee_id')
        payment_method = request.form.get('payment_method', 'Наличные')
        notes = request.form.get('notes', '')
        
        # Получаем выбранные товары из формы
        product_ids = request.form.getlist('product_id[]')
        quantities = request.form.getlist('quantity[]')
        prices = request.form.getlist('price[]')
        
        if not product_ids or len(product_ids) == 0:
            flash('Выберите хотя бы один товар!', 'danger')
            return redirect(url_for('sale_add'))
        
        # Генерируем номер чека
        sale_number = f"S-{datetime.now().strftime('%Y%m%d')}-{Sale.query.count() + 1:04d}"
        
        # Создаём продажу
        sale = Sale(
            sale_number=sale_number,
            client_id=client_id,
            employee_id=employee_id if employee_id else None,
            user_id=current_user.id,
            payment_method=payment_method,
            notes=notes,
            status='Завершена'
        )
        db.session.add(sale)
        db.session.flush()  # Получаем sale.id
        
        total_amount = 0
        discount_amount = 0
        
        # Получаем клиента для расчёта скидки
        client = Client.query.get(client_id)
        client_discount = client.discount if client else 0
        
        # Добавляем товары в чек
        for i in range(len(product_ids)):
            product = Product.query.get(int(product_ids[i]))
            quantity = int(quantities[i])
            price = float(prices[i])
            
            # Проверяем наличие товара
            if product.quantity < quantity:
                flash(f'Недостаточно товара "{product.name}". Доступно: {product.quantity}', 'danger')
                db.session.rollback()
                return redirect(url_for('sale_add'))
            
            # Скидка на позицию
            item_discount = client_discount
            item_total = price * quantity
            item_discount_amount = item_total * item_discount / 100
            
            # Создаём строку чека
            sale_item = SaleItem(
                sale_id=sale.id,
                product_id=product.id,
                quantity=quantity,
                price=price,
                discount=item_discount,
                total=item_total - item_discount_amount
            )
            db.session.add(sale_item)
            
            # Списываем товар со склада
            product.quantity -= quantity
            
            total_amount += item_total
            discount_amount += item_discount_amount
        
        # Обновляем итоги в чеке
        sale.total_amount = total_amount
        sale.discount_amount = discount_amount
        sale.final_amount = total_amount - discount_amount
        
        # Обновляем статистику клиента
        if client:
            client.total_purchases += sale.final_amount
        
        db.session.commit()
        
        flash(f'Продажа №{sale_number} успешно оформлена! Сумма: {sale.final_amount:.2f} ₽', 'success')
        return redirect(url_for('sales'))
    
    return render_template('sale_form.html', title='Оформить продажу',
                          clients=clients, employees=employees, products=products)


@app.route('/sale/view/<int:sale_id>')
@login_required
def sale_view(sale_id):
    """Просмотр деталей продажи"""
    sale = Sale.query.get_or_404(sale_id)
    return render_template('sale_view.html', title=f'Чек №{sale.sale_number}', sale=sale)


@app.route('/sale/delete/<int:sale_id>')
@login_required
def sale_delete(sale_id):
    """Удаление продажи (возврат товаров на склад)"""
    if current_user.role != 'admin':
        flash('Только администратор может удалять продажи', 'danger')
        return redirect(url_for('sales'))
    
    sale = Sale.query.get_or_404(sale_id)
    
    # Возвращаем товары на склад
    for item in sale.items:
        product = Product.query.get(item.product_id)
        if product:
            product.quantity += item.quantity
    
    # Уменьшаем статистику клиента
    if sale.client:
        sale.client.total_purchases -= sale.final_amount
    
    db.session.delete(sale)
    db.session.commit()
    
    flash(f'Продажа №{sale.sale_number} удалена. Товары возвращены на склад.', 'warning')
    return redirect(url_for('sales'))

# ============================================
# МОДУЛЬ РЕМОНТОВ
# ============================================

@app.route('/repairs')
@login_required
def repairs():
    """Просмотр списка ремонтов"""
    all_repairs = Repair.query.order_by(Repair.created_at.desc()).all()
    statuses = RepairStatus.query.order_by(RepairStatus.order).all()
    return render_template('repairs.html', title='Ремонты', repairs=all_repairs, statuses=statuses)


@app.route('/repair/add', methods=['GET', 'POST'])
@login_required
def repair_add():
    """Приём нового ремонта"""
    if current_user.role not in ['admin', 'manager', 'master']:
        flash('Недостаточно прав для приёма ремонтов', 'danger')
        return redirect(url_for('repairs'))
    
    clients = Client.query.order_by(Client.full_name).all()
    masters = Employee.query.filter_by(is_active=True).filter(
        Employee.position.contains('Мастер') | Employee.position.contains('мастер')
    ).order_by(Employee.full_name).all()
    
    if request.method == 'POST':
        client_id = request.form.get('client_id')
        device_type = request.form.get('device_type')
        device_model = request.form.get('device_model')
        serial_number = request.form.get('serial_number')
        issue_description = request.form.get('issue_description')
        master_id = request.form.get('master_id')
        estimated_cost = float(request.form.get('estimated_cost', 0)) if request.form.get('estimated_cost') else None
        deadline_str = request.form.get('deadline')
        notes = request.form.get('notes', '')
        
        # Генерируем номер заказа
        repair_number = f"R-{datetime.now().strftime('%Y%m%d')}-{Repair.query.count() + 1:04d}"
        
        deadline = None
        if deadline_str:
            deadline = datetime.strptime(deadline_str, '%Y-%m-%d').date()
        
        repair = Repair(
            repair_number=repair_number,
            client_id=client_id,
            device_type=device_type,
            device_model=device_model,
            serial_number=serial_number,
            issue_description=issue_description,
            employee_id=master_id if master_id else None,
            user_id=current_user.id,
            estimated_cost=estimated_cost,
            deadline=deadline,
            notes=notes,
            status_id=1  # Статус "Принят"
        )
        db.session.add(repair)
        db.session.commit()
        
        flash(f'Заказ на ремонт №{repair_number} успешно принят!', 'success')
        return redirect(url_for('repairs'))
    
    return render_template('repair_form.html', title='Приём в ремонт',
                          clients=clients, masters=masters)


@app.route('/repair/edit/<int:repair_id>', methods=['GET', 'POST'])
@login_required
def repair_edit(repair_id):
    """Редактирование ремонта"""
    if current_user.role not in ['admin', 'manager', 'master']:
        flash('Недостаточно прав', 'danger')
        return redirect(url_for('repairs'))
    
    repair = Repair.query.get_or_404(repair_id)
    statuses = RepairStatus.query.order_by(RepairStatus.order).all()
    masters = Employee.query.filter_by(is_active=True).filter(
        Employee.position.contains('Мастер') | Employee.position.contains('мастер')
    ).order_by(Employee.full_name).all()
    
    if request.method == 'POST':
        repair.device_type = request.form.get('device_type')
        repair.device_model = request.form.get('device_model')
        repair.serial_number = request.form.get('serial_number')
        repair.issue_description = request.form.get('issue_description')
        repair.diagnosis = request.form.get('diagnosis')
        repair.work_performed = request.form.get('work_performed')
        repair.employee_id = request.form.get('master_id') or None
        
        # Стоимость
        parts_cost = float(request.form.get('parts_cost', 0)) if request.form.get('parts_cost') else 0
        labor_cost = float(request.form.get('labor_cost', 0)) if request.form.get('labor_cost') else 0
        repair.parts_cost = parts_cost
        repair.labor_cost = labor_cost
        repair.final_cost = parts_cost + labor_cost
        
        repair.status_id = int(request.form.get('status_id', 1))
        repair.warranty_months = int(request.form.get('warranty_months', 1))
        repair.notes = request.form.get('notes', '')
        
        deadline_str = request.form.get('deadline')
        if deadline_str:
            repair.deadline = datetime.strptime(deadline_str, '%Y-%m-%d').date()
        
        # Если статус "Готов" или "Выдан", фиксируем дату
        if repair.status_id == 3 and not repair.completed_at:  # Готов
            repair.completed_at = datetime.utcnow()
        elif repair.status_id == 4 and not repair.issued_at:  # Выдан
            repair.issued_at = datetime.utcnow()
        
        db.session.commit()
        flash(f'Заказ №{repair.repair_number} обновлён!', 'success')
        return redirect(url_for('repairs'))
    
    return render_template('repair_form.html', title='Редактировать ремонт',
                          repair=repair, statuses=statuses, masters=masters,
                          clients=None)


@app.route('/repair/view/<int:repair_id>')
@login_required
def repair_view(repair_id):
    """Просмотр деталей ремонта"""
    repair = Repair.query.get_or_404(repair_id)
    return render_template('repair_view.html', title=f'Заказ №{repair.repair_number}', repair=repair)


@app.route('/repair/delete/<int:repair_id>')
@login_required
def repair_delete(repair_id):
    """Удаление ремонта"""
    if current_user.role != 'admin':
        flash('Только администратор может удалять ремонты', 'danger')
        return redirect(url_for('repairs'))
    
    repair = Repair.query.get_or_404(repair_id)
    number = repair.repair_number
    db.session.delete(repair)
    db.session.commit()
    
    flash(f'Заказ №{number} удалён!', 'warning')
    return redirect(url_for('repairs'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='127.0.0.1', port=5000)