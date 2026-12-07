# -*- coding: utf-8 -*-
"""Наполнение базы данных демонстрационными данными.

Даты лицензий и сеансов вычисляются относительно текущей даты, поэтому
показатели «истекающие» и «просроченные» лицензии, а также диаграммы
компьютерного времени всегда отображаются корректно при демонстрации.
"""
import random
from datetime import date, datetime, timedelta

from . import db
from .models import (User, Department, Employee, Computer, Software, License,
                     Installation, WorkSession)

random.seed(42)


def seed_database():
    """Создать демонстрационный набор данных, если база пуста."""
    if User.query.first():
        return False  # данные уже загружены

    today = date.today()

    # --- Учётные записи -------------------------------------------------
    admin = User(username="admin", full_name="Администратор системы", role="admin")
    admin.set_password("admin")
    operator = User(username="operator", full_name="Петрова Анна Сергеевна",
                    role="operator")
    operator.set_password("operator")
    db.session.add_all([admin, operator])

    # --- Подразделения --------------------------------------------------
    dep_names = [
        ("Отдел информационных технологий", "Соколов Д. В.", "каб. 305"),
        ("Финансовое управление", "Морозова Е. А.", "каб. 210"),
        ("Отдел кадров", "Васильева Л. Н.", "каб. 118"),
        ("Юридический отдел", "Кузнецов А. П.", "каб. 224"),
        ("Отдел по работе с обращениями граждан", "Новикова Т. И.", "каб. 102"),
        ("Отдел муниципальных закупок", "Зайцев Р. О.", "каб. 312"),
        ("Архивный отдел", "Фёдорова Г. С.", "каб. 014"),
    ]
    departments = [Department(name=n, head=h, location=loc) for n, h, loc in dep_names]
    db.session.add_all(departments)
    db.session.flush()

    # --- Сотрудники -----------------------------------------------------
    positions = ["главный специалист", "ведущий специалист", "специалист 1 категории",
                 "начальник отдела", "консультант", "инспектор"]
    surnames = ["Иванов И. И.", "Смирнова О. В.", "Кузнецов А. П.", "Попова М. Д.",
                "Соколов Д. В.", "Лебедева Н. К.", "Козлов В. А.", "Новикова Т. И.",
                "Морозов С. Е.", "Волкова Е. Р.", "Алексеев П. Н.", "Семёнова И. О.",
                "Егоров А. М.", "Павлова Ю. С.", "Степанов Н. В.", "Орлова А. А.",
                "Никитин Д. Г.", "Макарова Л. П.", "Захаров К. И.", "Сорокина В. Е.",
                "Белов А. С.", "Громова Н. Д."]
    employees = []
    for i, fio in enumerate(surnames):
        e = Employee(full_name=fio, position=random.choice(positions),
                     personnel_number=f"{1000 + i}",
                     email=f"user{i + 1}@odintsovo.gov.ru",
                     department_id=departments[i % len(departments)].id)
        employees.append(e)
    db.session.add_all(employees)
    db.session.flush()

    # --- Программные средства (реестр ПО) -------------------------------
    sw_defs = [
        # name, version, vendor, category, license_type, unit_cost
        ("Astra Linux Special Edition", "1.7", "ООО «РусБИТех-Астра»", "system", "proprietary", 12500),
        ("Microsoft Windows 10 Pro", "22H2", "Microsoft", "system", "oem", 0),
        ("МойОфис Стандартный", "2.8", "ООО «Новые облачные технологии»", "app", "proprietary", 4900),
        ("Microsoft Office 2019", "2019", "Microsoft", "app", "proprietary", 18900),
        ("LibreOffice", "7.6", "The Document Foundation", "app", "free", 0),
        ("1С:Предприятие 8.3", "8.3.24", "ООО «1С»", "app", "proprietary", 26000),
        ("КонсультантПлюс", "2024", "ЗАО «Консультант Плюс»", "app", "subscription", 21000),
        ("ГАРАНТ", "2024", "ООО «НПП Гарант-Сервис»", "app", "subscription", 19500),
        ("Kaspersky Endpoint Security", "12.4", "АО «Лаборатория Касперского»", "security", "subscription", 2100),
        ("Dr.Web Desktop Security Suite", "12.0", "ООО «Доктор Веб»", "security", "subscription", 1890),
        ("КриптоПро CSP", "5.0", "ООО «КриптоПро»", "security", "proprietary", 2700),
        ("ViPNet Client", "4.5", "АО «ИнфоТеКС»", "security", "proprietary", 5400),
        ("Яндекс Браузер", "24.4", "ООО «Яндекс»", "app", "free", 0),
        ("Google Chrome", "124", "Google LLC", "app", "free", 0),
        ("7-Zip", "23.01", "Игорь Павлов", "util", "free", 0),
        ("Adobe Acrobat Reader", "2024", "Adobe Inc.", "util", "free", 0),
        ("PostgreSQL", "16", "PostgreSQL Global Development Group", "dbms", "free", 0),
        ("ABBYY FineReader", "15", "ООО «Аби Продакшн»", "app", "proprietary", 11900),
    ]
    software = []
    for name, ver, vendor, cat, lic, cost in sw_defs:
        s = Software(name=name, version=ver, vendor=vendor, category=cat,
                     license_type=lic, unit_cost=cost)
        software.append(s)
    db.session.add_all(software)
    db.session.flush()
    sw = {s.name: s for s in software}

    # --- Лицензии -------------------------------------------------------
    def add_license(name, key, doc, acquired_days_ago, expires_in_days, seats, cost):
        s = sw[name]
        lic = License(
            software_id=s.id, license_key=key, document=doc,
            acquired_at=today - timedelta(days=acquired_days_ago),
            expires_at=None if expires_in_days is None else today + timedelta(days=expires_in_days),
            seats=seats, cost=cost)
        db.session.add(lic)
        db.session.flush()
        return lic

    lic_map = {}
    lic_map["astra"] = add_license("Astra Linux Special Edition", "ASTRA-7711-22", "ГК-14/2023", 400, None, 15, 187500)
    lic_map["myoffice"] = add_license("МойОфис Стандартный", "MO-2024-5588", "ГК-22/2024", 200, 165, 20, 98000)
    lic_map["office"] = add_license("Microsoft Office 2019", "MSO-2019-0091", "ГК-08/2022", 700, 200, 10, 189000)
    lic_map["1c"] = add_license("1С:Предприятие 8.3", "1C-83-44120", "ГК-31/2023", 300, 320, 5, 130000)
    lic_map["consultant"] = add_license("КонсультантПлюс", "KP-2024-7781", "ГК-05/2024", 150, 24, 8, 168000)  # истекает скоро
    lic_map["garant"] = add_license("ГАРАНТ", "GR-2024-3310", "ГК-06/2024", 160, 12, 6, 117000)  # истекает скоро
    lic_map["kaspersky"] = add_license("Kaspersky Endpoint Security", "KES-124-99001", "ГК-12/2024", 120, 240, 35, 73500)
    lic_map["drweb"] = add_license("Dr.Web Desktop Security Suite", "DW-12-44502", "ГК-19/2023", 420, -15, 10, 18900)  # просрочена
    lic_map["cryptopro"] = add_license("КриптоПро CSP", "CP-50-77120", "ГК-03/2023", 500, None, 25, 67500)
    lic_map["vipnet"] = add_license("ViPNet Client", "VPN-45-22001", "ГК-29/2023", 350, 90, 12, 64800)
    lic_map["abbyy"] = add_license("ABBYY FineReader", "ABF-15-66001", "ГК-17/2024", 90, 280, 3, 35700)

    # --- АРМ (компьютеры) -----------------------------------------------
    os_variants = ["Astra Linux SE 1.7", "Windows 10 Pro 22H2", "Windows 11 Pro 23H2"]
    cpus = ["Intel Core i3-10100", "Intel Core i5-11400", "Intel Core i5-12400",
            "AMD Ryzen 5 5600G", "Intel Core i3-12100"]
    computers = []
    for i in range(30):
        dep = departments[i % len(departments)]
        resp = employees[i % len(employees)]
        status = "active" if i < 27 else random.choice(["repair", "decommissioned"])
        c = Computer(
            inventory_number=f"АРМ-{101 + i}",
            hostname=f"ADM-PC-{101 + i:03d}",
            ip_address=f"192.168.{10 + i // 10}.{20 + i}",
            mac_address=":".join(f"{random.randint(0, 255):02X}" for _ in range(6)),
            cpu=random.choice(cpus),
            ram_gb=random.choice([4, 8, 8, 16]),
            disk_gb=random.choice([256, 512, 512, 1000]),
            os_name=random.choice(os_variants),
            status=status,
            commissioned_at=today - timedelta(days=random.randint(200, 1500)),
            department_id=dep.id, responsible_id=resp.id)
        computers.append(c)
    db.session.add_all(computers)
    db.session.flush()

    # --- Установки ПО на АРМ --------------------------------------------
    # Базовое ПО ставится почти везде; платное — с лицензией; намеренно
    # создаются нарушения (проприетарное ПО без лицензии и с истёкшей лицензией).
    free_everywhere = ["7-Zip", "Adobe Acrobat Reader", "Яндекс Браузер"]
    for idx, c in enumerate(computers):
        if c.status == "decommissioned":
            continue
        installs = []
        # Операционная система.
        if "Astra" in c.os_name:
            installs.append(("Astra Linux Special Edition", lic_map["astra"]))
        else:
            installs.append(("Microsoft Windows 10 Pro", None))  # OEM, лицензия в поставке
        # Офисный пакет.
        if idx % 3 == 0:
            installs.append(("Microsoft Office 2019", lic_map["office"]))
        elif idx % 3 == 1:
            installs.append(("МойОфис Стандартный", lic_map["myoffice"]))
        else:
            installs.append(("LibreOffice", None))  # свободное ПО
        # Антивирус.
        if idx % 2 == 0:
            installs.append(("Kaspersky Endpoint Security", lic_map["kaspersky"]))
        else:
            # На части АРМ — Dr.Web с просроченной лицензией (нарушение).
            installs.append(("Dr.Web Desktop Security Suite", lic_map["drweb"]))
        # Средства криптозащиты.
        installs.append(("КриптоПро CSP", lic_map["cryptopro"]))
        if idx % 4 == 0:
            installs.append(("ViPNet Client", lic_map["vipnet"]))
        # Справочно-правовые системы.
        if idx % 5 == 0:
            installs.append(("КонсультантПлюс", lic_map["consultant"]))
        if idx % 6 == 0:
            installs.append(("ГАРАНТ", lic_map["garant"]))
        # 1С — в финансовом управлении и закупках.
        if c.department_id in (departments[1].id, departments[5].id):
            installs.append(("1С:Предприятие 8.3", lic_map["1c"]))
        # ABBYY FineReader — намеренно без лицензии на нескольких АРМ (нарушение).
        if idx in (3, 9, 15, 21):
            installs.append(("ABBYY FineReader", None))  # нарушение: проприетарное без лицензии
        # Свободное ПО.
        for fname in free_everywhere:
            installs.append((fname, None))
        if idx % 3 == 2:
            installs.append(("Google Chrome", None))

        for sname, lic in installs:
            db.session.add(Installation(
                computer_id=c.id, software_id=sw[sname].id,
                license_id=(lic.id if lic else None),
                installed_at=c.commissioned_at + timedelta(days=random.randint(0, 30))))

    # --- Сеансы работы (учёт компьютерного времени) ---------------------
    # Журнал за последние 30 календарных дней по будням.
    active_computers = [c for c in computers if c.status == "active"]
    for day_offset in range(30, -1, -1):
        d = today - timedelta(days=day_offset)
        if d.weekday() >= 5:  # суббота/воскресенье — пропуск
            continue
        for c in active_computers:
            if random.random() < 0.12:  # 12% АРМ в день не используются
                continue
            emp = c.responsible
            start_h = random.choice([8, 9, 9, 9, 10])
            start_m = random.choice([0, 5, 12, 18, 27, 35])
            login = datetime(d.year, d.month, d.day, start_h, start_m)
            work_hours = random.choice([6, 7, 7, 8, 8, 8, 9])
            logout = login + timedelta(hours=work_hours, minutes=random.randint(0, 55))
            s = WorkSession(computer_id=c.id, employee_id=emp.id,
                            login_time=login, logout_time=logout,
                            work_date=d, note="")
            s.compute_duration()
            db.session.add(s)

    db.session.commit()
    return True
