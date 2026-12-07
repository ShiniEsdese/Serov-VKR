# -*- coding: utf-8 -*-
"""Модуль авторизации и управления учётными записями."""
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user

from .. import db
from ..models import User
from ..security import admin_required

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Страница входа в систему."""
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()
        if user and user.is_active and user.check_password(password):
            login_user(user)
            flash(f"Добро пожаловать, {user.full_name}!", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("main.dashboard"))
        flash("Неверное имя пользователя или пароль.", "danger")
    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    """Выход из системы."""
    logout_user()
    flash("Вы вышли из системы.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/users")
@admin_required
def users():
    """Управление учётными записями (только для администратора)."""
    all_users = User.query.order_by(User.username).all()
    return render_template("auth/users.html", users=all_users)


@auth_bp.route("/users/create", methods=["GET", "POST"])
@admin_required
def create_user():
    """Создание новой учётной записи."""
    if request.method == "POST":
        user = User(
            username=request.form["username"].strip(),
            full_name=request.form["full_name"].strip(),
            role=request.form.get("role", "operator"),
            is_active=True,
        )
        user.set_password(request.form["password"])
        db.session.add(user)
        db.session.commit()
        flash("Учётная запись создана.", "success")
        return redirect(url_for("auth.users"))
    return render_template("auth/user_form.html")
