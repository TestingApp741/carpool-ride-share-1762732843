import os
from datetime import datetime
from enum import Enum

from flask import current_app
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Float,
    Boolean,
    ForeignKey,
    Text,
    Enum as SqlEnum,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship, backref
from sqlalchemy.exc import SQLAlchemyError

# Initialize SQLAlchemy instance; actual app config done in app.py
db = SQLAlchemy()


class UserRole(Enum):
    RIDER = "rider"
    DRIVER = "driver"
    ADMIN = "admin"


class BookingStatus(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class MessageStatus(Enum):
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"


class User(db.Model):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    name = Column(String(100), nullable=False)
    photo_url = Column(String(512), nullable=True)
    phone_number = Column(String(20), nullable=True)
    role = Column(SqlEnum(UserRole), nullable=False, default=UserRole.RIDER)
    vehicle_make = Column(String(50), nullable=True)
    vehicle_model = Column(String(50), nullable=True)
    vehicle_year = Column(Integer, nullable=True)
    vehicle_license_plate = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    rides_offered = relationship("Ride", back_populates="driver", cascade="all, delete-orphan")
    bookings = relationship("Booking", back_populates="rider", cascade="all, delete-orphan")
    messages_sent = relationship("Message", foreign_keys="Message.sender_id", back_populates="sender", cascade="all, delete-orphan")
    messages_received = relationship("Message", foreign_keys="Message.receiver_id", back_populates="receiver", cascade="all, delete-orphan")
    reviews_written = relationship("Review", foreign_keys="Review.reviewer_id", back_populates="reviewer", cascade="all, delete-orphan")
    reviews_received = relationship("Review", foreign_keys="Review.reviewee_id", back_populates="reviewee", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User id={self.id} email={self.email} role={self.role.value}>"


class Ride(db.Model):
    __tablename__ = "rides"

    id = Column(Integer, primary_key=True)
    driver_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    origin = Column(String(255), nullable=False, index=True)
    destination = Column(String(255), nullable=False, index=True)
    departure_datetime = Column(DateTime, nullable=False, index=True)
    available_seats = Column(Integer, nullable=False)
    price = Column(Float, nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    driver = relationship("User", back_populates="rides_offered")
    bookings = relationship("Booking", back_populates="ride", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_rides_origin_destination_departure", "origin", "destination", "departure_datetime"),
    )

    def __repr__(self):
        return f"<Ride id={self.id} driver_id={self.driver_id} {self.origin} -> {self.destination} @ {self.departure_datetime.isoformat()}>"


class Booking(db.Model):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True)
    ride_id = Column(Integer, ForeignKey("rides.id", ondelete="CASCADE"), nullable=False, index=True)
    rider_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    seats_requested = Column(Integer, nullable=False, default=1)
    status = Column(SqlEnum(BookingStatus), nullable=False, default=BookingStatus.PENDING)
    requested_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    message = Column(Text, nullable=True)

    ride = relationship("Ride", back_populates="bookings")
    rider = relationship("User", back_populates="bookings")

    __table_args__ = (
        UniqueConstraint("ride_id", "rider_id", name="uq_booking_ride_rider"),
    )

    def __repr__(self):
        return f"<Booking id={self.id} ride_id={self.ride_id} rider_id={self.rider_id} status={self.status.value}>"


class Message(db.Model):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True)
    sender_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    receiver_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    ride_id = Column(Integer, ForeignKey("rides.id", ondelete="CASCADE"), nullable=True, index=True)
    content = Column(Text, nullable=False)
    sent_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(SqlEnum(MessageStatus), nullable=False, default=MessageStatus.SENT)

    sender = relationship("User", foreign_keys=[sender_id], back_populates="messages_sent")
    receiver = relationship("User", foreign_keys=[receiver_id], back_populates="messages_received")
    ride = relationship("Ride", backref=backref("messages", cascade="all, delete-orphan"))

    def __repr__(self):
        return f"<Message id={self.id} sender_id={self.sender_id} receiver_id={self.receiver_id} sent_at={self.sent_at.isoformat()}>"


class Review(db.Model):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True)
    reviewer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewee_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    ride_id = Column(Integer, ForeignKey("rides.id", ondelete="CASCADE"), nullable=True, index=True)
    rating = Column(Integer, nullable=False)  # 1 to 5 scale
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    reviewer = relationship("User", foreign_keys=[reviewer_id], back_populates="reviews_written")
    reviewee = relationship("User", foreign_keys=[reviewee_id], back_populates="reviews_received")
    ride = relationship("Ride", backref=backref("reviews", cascade="all, delete-orphan"))

    __table_args__ = (
        UniqueConstraint("reviewer_id", "reviewee_id", "ride_id", name="uq_review_unique"),
    )

    def __repr__(self):
        return f"<Review id={self.id} reviewer_id={self.reviewer_id} reviewee_id={self.reviewee_id} rating={self.rating}>"


def init_db(app):
    """
    Initialize the database with the Flask app context.
    This function binds the SQLAlchemy instance to the app and creates all tables.
    """
    try:
        db.init_app(app)
        with app.app_context():
            db.create_all()
            current_app.logger.info("Database tables created successfully.")
    except SQLAlchemyError as e:
        current_app.logger.error(f"Database initialization error: {e}")
        raise


def get_db_session():
    """
    Provides a new SQLAlchemy session scoped to the current Flask app context.
    Ensures stateless sessions per request for horizontal scaling.
    """
    try:
        session = db.session
        return session
    except SQLAlchemyError as e:
        current_app.logger.error(f"Failed to get DB session: {e}")
        raise


# Guidance for environment variables setup (not code, but documentation string)
ENVIRONMENT_VARIABLES_SETUP = """
To securely configure your environment variables for database connectivity and API keys:

1. Create a `.env` file in your project root (do NOT commit this file to version control).
2. Add the following variables with your actual credentials:

    DATABASE_URL=postgresql+psycopg2://username:password@hostname:port/dbname
    OPENAI_API_KEY=your_openai_api_key_here

3. Use a library like `python-dotenv` to load these variables automatically in development.
4. In production, configure your deployment environment to set these variables securely.
5. Never print, log, or expose these secrets in your code or logs.

Example usage in Flask app configuration:

    import os
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
    openai_api_key = os.getenv('OPENAI_API_KEY')

Always validate that these environment variables are set before starting the app.
"""

# Expose all models and db instance for import convenience
__all__ = [
    "db",
    "User",
    "Ride",
    "Booking",
    "Message",
    "Review",
    "UserRole",
    "BookingStatus",
    "MessageStatus",
    "init_db",
    "get_db_session",
]