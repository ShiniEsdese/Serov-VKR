# -*- coding: utf-8 -*-
"""Модуль учёта программных средств: реестр ПО, лицензии, установки."""
from datetime import datetime

from flask import (Blueprint, render_template, redirect, url_for, request,
                   flash, abort)
from flask_login import login_required

from .. import db
from ..models import Software, License, Installation, Computer
from ..security import role_required

software_bp = Blueprint("software", __name__, url_prefix="/software")


def _parse_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date() if value else None
    except ValueError:
        return None


# --- Реестр программных продуктов -----------------------------------------
@software_bp.route("/")
@login_required
def list_software():
    """Реестр программных продуктов с фильтром по категории."""
    category = request.args.get("category")
    query = Software.query
    if category:
        query = query.filter_by(category=category)
    items = query.order_by(Software.name).all()
    return render_template("software/list.html", items=items, category=category,
                           category_titles=Software.CATEGORY_TITLES)


@software_bp.route("/<int:sid>")
@login_required
def detail(sid):
    """Карточка ПО: сведения, лицензии, установки на АРМ."""
    s = db.session.get(Software, sid) or abort(404)
    return render_template("software/detail.html", s=s)


@software_bp.route("/create", methods=["GET", "POST"])
@role_required("admin", "operator")
def create():
    if request.method == "POST":
        s = Software(
            name=request.form["name"].strip(),
            version=request.form.get("version", "").strip(),
            vendor=request.form.get("vendor", "").strip(),
            category=request.form.get("category", "app"),
            license_type=request.form.get("license_type", "proprietary"),
            unit_cost=request.form.get("unit_cost", type=float) or 0.0,
        )
        db.session.add(s)
        db.session.commit()
        flash("Программный продукт добавлен в реестр.", "success")
        return redirect(url_for("software.detail", sid=s.id))
    return render_template("software/form.html", s=None,
                           category_titles=Software.CATEGORY_TITLES,
                           license_titles=Software.LICENSE_TITLES)


@software_bp.route("/<int:sid>/edit", methods=["GET", "POST"])
@role_required("admin", "operator")
def edit(sid):
    s = db.session.get(Software, sid) or abort(404)
    if request.method == "POST":
        s.name = request.form["name"].strip()
        s.version = request.form.get("version", "").strip()
        s.vendor = request.form.get("vendor", "").strip()
        s.category = request.form.get("category", "app")
        s.license_type = request.form.get("license_type", "proprietary")
        s.unit_cost = request.form.get("unit_cost", type=float) or 0.0
        db.session.commit()
        flash("Сведения о ПО обновлены.", "success")
        return redirect(url_for("software.detail", sid=s.id))
    return render_template("software/form.html", s=s,
                           category_titles=Software.CATEGORY_TITLES,
                           license_titles=Software.LICENSE_TITLES)


@software_bp.route("/<int:sid>/delete", methods=["POST"])
@role_required("admin")
def delete(sid):
    s = db.session.get(Software, sid) or abort(404)
    db.session.delete(s)
    db.session.commit()
    flash("Программный продукт удалён.", "info")
    return redirect(url_for("software.list_software"))


# --- Лицензии -------------------------------------------------------------
@software_bp.route("/licenses")
@login_required
def list_licenses():
    """Реестр лицензий с подсветкой истекающих и просроченных."""
    licenses = License.query.join(Software).order_by(Software.name).all()
    return render_template("software/licenses.html", licenses=licenses)


@software_bp.route("/<int:sid>/licenses/create", methods=["GET", "POST"])
@role_required("admin", "operator")
def create_license(sid):
    s = db.session.get(Software, sid) or abort(404)
    if request.method == "POST":
        lic = License(
            software_id=s.id,
            license_key=request.form.get("license_key", "").strip(),
            document=request.form.get("document", "").strip(),
            acquired_at=_parse_date(request.form.get("acquired_at")),
            expires_at=_parse_date(request.form.get("expires_at")),
            seats=request.form.get("seats", type=int) or 1,
            cost=request.form.get("cost", type=float) or 0.0,
        )
        db.session.add(lic)
        db.session.commit()
        flash("Лицензия добавлена.", "success")
        return redirect(url_for("software.detail", sid=s.id))
    return render_template("software/license_form.html", s=s, lic=None)


@software_bp.route("/licenses/<int:lid>/delete", methods=["POST"])
@role_required("admin")
def delete_license(lid):
    lic = db.session.get(License, lid) or abort(404)
    sid = lic.software_id
    db.session.delete(lic)
    db.session.commit()
    flash("Лицензия удалена.", "info")
    return redirect(url_for("software.detail", sid=sid))


# --- Установки ПО на АРМ ---------------------------------------------------
@software_bp.route("/installations/create", methods=["GET", "POST"])
@role_required("admin", "operator")
def create_installation():
    """Регистрация факта установки ПО на АРМ."""
    if request.method == "POST":
        inst = Installation(
            computer_id=request.form.get("computer_id", type=int),
            software_id=request.form.get("software_id", type=int),
            license_id=request.form.get("license_id", type=int) or None,
            installed_at=_parse_date(request.form.get("installed_at")),
        )
        db.session.add(inst)
        db.session.commit()
        flash("Установка ПО зарегистрирована.", "success")
        return redirect(url_for("computers.detail", cid=inst.computer_id))
    return render_template(
        "software/installation_form.html",
        computers=Computer.query.order_by(Computer.hostname).all(),
        software=Software.query.order_by(Software.name).all(),
        licenses=License.query.all(),
        preselect_computer=request.args.get("computer", type=int),
    )


@software_bp.route("/installations/<int:iid>/delete", methods=["POST"])
@role_required("admin", "operator")
def delete_installation(iid):
    inst = db.session.get(Installation, iid) or abort(404)
    cid = inst.computer_id
    db.session.delete(inst)
    db.session.commit()
    flash("Запись об установке удалена.", "info")
    return redirect(url_for("computers.detail", cid=cid))
