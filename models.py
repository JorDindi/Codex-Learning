from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    external_order_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    source_url = db.Column(db.String(512), nullable=False)

    customer_name = db.Column(db.String(255))
    customer_email = db.Column(db.String(255))
    customer_phone = db.Column(db.String(64))

    order_status = db.Column(db.String(128))
    crm_status = db.Column(db.String(128), default="new")
    alert_level = db.Column(db.String(32), default="none")
    followup_at = db.Column(db.DateTime)

    total_price = db.Column(db.String(64))
    currency = db.Column(db.String(16))

    shipment_details = db.Column(db.Text)
    invoice_details = db.Column(db.Text)
    notes = db.Column(db.Text)

    raw_payload = db.Column(db.Text)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    items = db.relationship("OrderItem", backref="order", cascade="all, delete-orphan", lazy=True)


class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("order.id"), nullable=False)

    sku = db.Column(db.String(128))
    name = db.Column(db.String(255))
    qty = db.Column(db.String(32))
    price = db.Column(db.String(64))
