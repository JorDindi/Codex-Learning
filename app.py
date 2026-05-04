import os
from datetime import datetime

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, url_for

from models import Order, OrderItem, db
from scraper import scrape_order

load_dotenv()


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///crm.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    with app.app_context():
        db.create_all()

    @app.get("/")
    def index():
        orders = Order.query.order_by(Order.updated_at.desc()).all()
        return render_template("index.html", orders=orders)

    @app.post("/import")
    def import_order():
        order_id = request.form.get("order_id", "").strip()
        if not order_id:
            flash("חובה להזין מספר הזמנה", "error")
            return redirect(url_for("index"))

        try:
            scraped = scrape_order(order_id)
        except Exception as exc:
            flash(f"הייבוא נכשל: {exc}", "error")
            return redirect(url_for("index"))

        order = Order.query.filter_by(external_order_id=order_id).first()
        if not order:
            order = Order(external_order_id=order_id, source_url=scraped.source_url)
            db.session.add(order)

        order.source_url = scraped.source_url
        order.customer_name = scraped.customer_name
        order.customer_email = scraped.customer_email
        order.customer_phone = scraped.customer_phone
        order.order_status = scraped.order_status
        order.total_price = scraped.total_price
        order.currency = scraped.currency
        order.shipment_details = scraped.shipment_details
        order.invoice_details = scraped.invoice_details
        order.raw_payload = scraped.raw_payload

        OrderItem.query.filter_by(order=order).delete()
        for item in scraped.items:
            db.session.add(
                OrderItem(
                    order=order,
                    sku=item.get("sku"),
                    name=item.get("name"),
                    qty=item.get("qty"),
                    price=item.get("price"),
                )
            )

        db.session.commit()
        flash(f"Order {order_id} יובאה בהצלחה", "success")
        return redirect(url_for("order_detail", order_id=order.id))

    @app.get("/orders/<int:order_id>")
    def order_detail(order_id: int):
        order = Order.query.get_or_404(order_id)
        return render_template("order_detail.html", order=order)

    @app.post("/orders/<int:order_id>/update")
    def update_order(order_id: int):
        order = Order.query.get_or_404(order_id)

        order.crm_status = request.form.get("crm_status", order.crm_status)
        order.alert_level = request.form.get("alert_level", order.alert_level)
        followup = request.form.get("followup_at", "").strip()
        order.notes = request.form.get("notes", "")

        if followup:
            order.followup_at = datetime.fromisoformat(followup)
        else:
            order.followup_at = None

        db.session.commit()
        flash("פרטי ה-CRM עודכנו", "success")
        return redirect(url_for("order_detail", order_id=order.id))

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
