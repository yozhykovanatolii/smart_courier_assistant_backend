from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Float, Boolean
from sqlalchemy.orm import DeclarativeBase, relationship
from sqlalchemy.dialects.postgresql import ARRAY
from datetime import datetime

class Base(DeclarativeBase):
    id = Column(Integer, primary_key=True)

class User(Base):
    __tablename__ = 'users'
    
    email = Column(String, nullable=False)
    password = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    phone_number = Column(String, nullable=False)
    avatar_url = Column(String, nullable=False)
    is_verified = Column(Boolean, default = False, nullable=False)
    created_at = Column(DateTime, default = datetime.now)
    
    
class Route(Base):
    __tablename__ = 'routes'
    
    courier_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    recommendation = Column(String, default = '', nullable=False)
    created_at = Column(DateTime, default = datetime.now)
    
    
class Order(Base):
    __tablename__ = 'orders'
    
    route_id = Column(Integer, ForeignKey('routes.id'), nullable=False)
    client_full_name = Column(String, nullable=False)
    client_phone_number = Column(String, nullable=False)
    delivery_risk = Column(String, default = 'Unknown')
    status = Column(String, default = 'Active')
    planned_eta = Column(DateTime, default = datetime.now)
    address = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    delivery_by = Column(DateTime, nullable=False)
    bottle_quantity = Column(Integer, nullable=False)
    order_index = Column(Integer, default=0, nullable=False)
    proof_delivery = relationship(
        "DeliveryConfirmation",
        uselist=False,
        lazy='raise'
    )
    
    
class DeliveryConfirmation(Base):
    __tablename__ = 'delivery_confirmations'
    
    order_id = Column(Integer, ForeignKey('orders.id', ondelete='CASCADE'), unique=True, nullable=False)
    delivery_type = Column(String(20), nullable=False)
    empties_collected = Column(Integer, default=0, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    order_photos_url = Column(ARRAY(String), default=None, nullable=True)
    confirmed_at = Column(DateTime, default=datetime.now, nullable=False)