# -*- coding: utf-8 -*-
"""Модели данных (ORM SQLAlchemy) информационной системы.

Предметная область: учёт компьютерного (рабочего) времени на АРМ локальной
вычислительной сети и учёт установленных программных средств с контролем
лицензионной чистоты.
"""
from datetime import datetime, date

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from . import db


class User(UserMixin, db.Model):
    """Пользователь информационной системы (учётная запись доступа)."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(128), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    # Роль доступа: 'admin' — администратор, 'operator' — оператор учёта.
    role = db.Column(db.String(16), nullable=False, default="operator")
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == "admin"

    @property
    def role_title(self):
        return {"admin": "Администратор", "operator": "Оператор"}.get(self.role, self.role)

    def __repr__(self):
        return f"<User {self.username}>"


class Department(db.Model):
    """Структурное подразделение (отдел) учреждения."""

    __tablename__ = "departments"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False, unique=True)
    head = db.Column(db.String(128))          # руководитель подразделения
    location = db.Column(db.String(128))      # размещение (кабинет, корпус)

    employees = db.relationship("Employee", back_populates="department")
    computers = db.relationship("Computer", back_populates="department")

    def __repr__(self):
        return f"<Department {self.name}>"


class Employee(db.Model):
    """Сотрудник учреждения — пользователь автоматизированного рабочего места."""

    __tablename__ = "employees"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(128), nullable=False)
    position = db.Column(db.String(128))            # должность
    personnel_number = db.Column(db.String(32))     # табельный номер
    email = db.Column(db.String(128))
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))

    department = db.relationship("Department", back_populates="employees")
    sessions = db.relationship("WorkSession", back_populates="employee")
    computers = db.relationship("Computer", back_populates="responsible")

    def __repr__(self):
        return f"<Employee {self.full_name}>"


class Computer(db.Model):
    """Автоматизированное рабочее место (АРМ) — узел локальной сети."""

    __tablename__ = "computers"

    id = db.Column(db.Integer, primary_key=True)
    inventory_number = db.Column(db.String(32), unique=True, nullable=False)  # инвентарный №
    hostname = db.Column(db.String(64), nullable=False)    # сетевое имя
    ip_address = db.Column(db.String(15))
    mac_address = db.Column(db.String(17))
    cpu = db.Column(db.String(64))
    ram_gb = db.Column(db.Integer)
    disk_gb = db.Column(db.Integer)
    os_name = db.Column(db.String(64))
    # Статус: 'active' — в эксплуатации, 'repair' — в ремонте, 'decommissioned' — списан.
    status = db.Column(db.String(16), default="active")
    commissioned_at = db.Column(db.Date)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    responsible_id = db.Column(db.Integer, db.ForeignKey("employees.id"))

    department = db.relationship("Department", back_populates="computers")
    responsible = db.relationship("Employee", back_populates="computers")
    installations = db.relationship("Installation", back_populates="computer",
                                    cascade="all, delete-orphan")
    sessions = db.relationship("WorkSession", back_populates="computer",
                               cascade="all, delete-orphan")

    STATUS_TITLES = {
        "active": "В эксплуатации",
        "repair": "В ремонте",
        "decommissioned": "Списан",
    }

    @property
    def status_title(self):
        return self.STATUS_TITLES.get(self.status, self.status)

    def __repr__(self):
        return f"<Computer {self.hostname} ({self.inventory_number})>"


class Software(db.Model):
    """Программный продукт (наименование ПО в реестре)."""

    __tablename__ = "software"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    version = db.Column(db.String(32))
    vendor = db.Column(db.String(128))      # издатель / правообладатель
    # Категория: 'system' — системное, 'app' — прикладное, 'util' — утилита,
    # 'dbms' — СУБД, 'security' — средство защиты информации.
    category = db.Column(db.String(16), default="app")
    # Тип лицензии: 'proprietary' — проприетарная, 'free' — свободная (open source),
    # 'oem' — OEM, 'subscription' — подписка.
    license_type = db.Column(db.String(16), default="proprietary")
    unit_cost = db.Column(db.Float, default=0.0)   # стоимость одной лицензии, руб.

    licenses = db.relationship("License", back_populates="software",
                               cascade="all, delete-orphan")
    installations = db.relationship("Installation", back_populates="software",
                                    cascade="all, delete-orphan")

    CATEGORY_TITLES = {
        "system": "Системное ПО",
        "app": "Прикладное ПО",
        "util": "Утилита",
        "dbms": "СУБД",
        "security": "Средство защиты информации",
    }
    LICENSE_TITLES = {
        "proprietary": "Проприетарная",
        "free": "Свободная (open source)",
        "oem": "OEM",
        "subscription": "Подписка",
    }

    @property
    def category_title(self):
        return self.CATEGORY_TITLES.get(self.category, self.category)

    @property
    def license_type_title(self):
        return self.LICENSE_TITLES.get(self.license_type, self.license_type)

    @property
    def is_free(self):
        return self.license_type == "free"

    @property
    def full_name(self):
        return f"{self.name} {self.version}".strip()

    def __repr__(self):
        return f"<Software {self.full_name}>"


class License(db.Model):
    """Лицензия (право использования) на программный продукт."""

    __tablename__ = "licenses"

    id = db.Column(db.Integer, primary_key=True)
    software_id = db.Column(db.Integer, db.ForeignKey("software.id"), nullable=False)
    license_key = db.Column(db.String(64))      # ключ / номер лицензии
    document = db.Column(db.String(64))         # № договора (основание)
    acquired_at = db.Column(db.Date)
    expires_at = db.Column(db.Date)             # NULL = бессрочная
    seats = db.Column(db.Integer, default=1)    # количество рабочих мест
    cost = db.Column(db.Float, default=0.0)     # стоимость лицензии, руб.

    software = db.relationship("Software", back_populates="licenses")
    installations = db.relationship("Installation", back_populates="license")

    @property
    def is_perpetual(self):
        return self.expires_at is None

    @property
    def days_left(self):
        if self.expires_at is None:
            return None
        return (self.expires_at - date.today()).days

    @property
    def is_expired(self):
        dl = self.days_left
        return dl is not None and dl < 0

    @property
    def used_seats(self):
        return len(self.installations)

    @property
    def free_seats(self):
        return (self.seats or 0) - self.used_seats

    def __repr__(self):
        return f"<License {self.license_key} of {self.software_id}>"


class Installation(db.Model):
    """Факт установки программного продукта на конкретный АРМ."""

    __tablename__ = "installations"

    id = db.Column(db.Integer, primary_key=True)
    computer_id = db.Column(db.Integer, db.ForeignKey("computers.id"), nullable=False)
    software_id = db.Column(db.Integer, db.ForeignKey("software.id"), nullable=False)
    license_id = db.Column(db.Integer, db.ForeignKey("licenses.id"))  # NULL = без лицензии
    installed_at = db.Column(db.Date, default=date.today)

    computer = db.relationship("Computer", back_populates="installations")
    software = db.relationship("Software", back_populates="installations")
    license = db.relationship("License", back_populates="installations")

    @property
    def legal_status(self):
        """Состояние лицензионной чистоты установки."""
        if self.software and self.software.is_free:
            return "free"        # свободное ПО, лицензия не требуется
        if self.license_id is None:
            return "unlicensed"  # проприетарное ПО без лицензии — нарушение
        if self.license and self.license.is_expired:
            return "expired"     # лицензия истекла
        return "licensed"        # лицензионное

    @property
    def legal_status_title(self):
        return {
            "free": "Свободное ПО",
            "unlicensed": "Без лицензии",
            "expired": "Лицензия истекла",
            "licensed": "Лицензионное",
        }.get(self.legal_status, self.legal_status)

    def __repr__(self):
        return f"<Installation comp={self.computer_id} soft={self.software_id}>"


class WorkSession(db.Model):
    """Сеанс работы на АРМ — единица учёта компьютерного времени."""

    __tablename__ = "work_sessions"

    id = db.Column(db.Integer, primary_key=True)
    computer_id = db.Column(db.Integer, db.ForeignKey("computers.id"), nullable=False)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    login_time = db.Column(db.DateTime, nullable=False)
    logout_time = db.Column(db.DateTime)
    duration_minutes = db.Column(db.Integer)   # продолжительность сеанса, мин.
    work_date = db.Column(db.Date, nullable=False, index=True)
    note = db.Column(db.String(255))

    computer = db.relationship("Computer", back_populates="sessions")
    employee = db.relationship("Employee", back_populates="sessions")

    def compute_duration(self):
        """Вычислить продолжительность сеанса в минутах по времени входа/выхода."""
        if self.login_time and self.logout_time:
            delta = self.logout_time - self.login_time
            self.duration_minutes = max(0, int(delta.total_seconds() // 60))
        return self.duration_minutes

    @property
    def duration_hhmm(self):
        m = self.duration_minutes or 0
        return f"{m // 60:02d}:{m % 60:02d}"

    def __repr__(self):
        return f"<WorkSession {self.work_date} comp={self.computer_id}>"
