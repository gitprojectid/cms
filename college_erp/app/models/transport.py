"""Transport and vehicle management models."""
from app.extensions import db
from app.models.base import BaseModel


class TransportVehicle(BaseModel):
    __tablename__ = "transport_vehicles"

    registration_number = db.Column(db.String(20), unique=True, nullable=False)
    vehicle_type = db.Column(db.String(40), default="bus")
    model = db.Column(db.String(80))
    capacity = db.Column(db.Integer, default=40)
    insurance_expiry = db.Column(db.Date)
    fitness_expiry = db.Column(db.Date)
    permit_expiry = db.Column(db.Date)
    driver_name = db.Column(db.String(150))
    driver_phone = db.Column(db.String(30))
    driver_license = db.Column(db.String(40))
    conductor_name = db.Column(db.String(150))
    gps_device_id = db.Column(db.String(60))
    last_service_date = db.Column(db.Date)
    odometer_km = db.Column(db.Numeric(10, 2), default=0)
    status = db.Column(db.String(20), default="active")


class TransportRoute(BaseModel):
    __tablename__ = "transport_routes"

    name = db.Column(db.String(120), nullable=False)
    code = db.Column(db.String(20))
    start_point = db.Column(db.String(150))
    end_point = db.Column(db.String(150))
    distance_km = db.Column(db.Numeric(8, 2), default=0)
    vehicle_id = db.Column(db.Integer, db.ForeignKey("transport_vehicles.id"))
    fare = db.Column(db.Numeric(10, 2), default=0)
    morning_time = db.Column(db.String(10))
    evening_time = db.Column(db.String(10))

    vehicle = db.relationship("TransportVehicle")
    stops = db.relationship("TransportStop", back_populates="route", cascade="all, delete-orphan")


class TransportStop(BaseModel):
    __tablename__ = "transport_stops"

    route_id = db.Column(db.Integer, db.ForeignKey("transport_routes.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    sequence = db.Column(db.Integer, default=1)
    arrival_time = db.Column(db.String(10))
    latitude = db.Column(db.Numeric(10, 6))
    longitude = db.Column(db.Numeric(10, 6))

    route = db.relationship("TransportRoute", back_populates="stops")


class TransportAllocation(BaseModel):
    __tablename__ = "transport_allocations"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    route_id = db.Column(db.Integer, db.ForeignKey("transport_routes.id"))
    stop_id = db.Column(db.Integer, db.ForeignKey("transport_stops.id"))
    pass_number = db.Column(db.String(30), unique=True)
    valid_from = db.Column(db.Date)
    valid_to = db.Column(db.Date)
    fare_paid = db.Column(db.Numeric(10, 2), default=0)
    status = db.Column(db.String(20), default="active")

    student = db.relationship("Student")
    route = db.relationship("TransportRoute")


class VehicleTrip(BaseModel):
    __tablename__ = "vehicle_trips"

    vehicle_id = db.Column(db.Integer, db.ForeignKey("transport_vehicles.id"))
    route_id = db.Column(db.Integer, db.ForeignKey("transport_routes.id"))
    trip_date = db.Column(db.Date)
    direction = db.Column(db.String(10))  # in/out
    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)
    students_count = db.Column(db.Integer, default=0)
    fuel_used_liters = db.Column(db.Numeric(8, 2), default=0)
    status = db.Column(db.String(20), default="scheduled")

    vehicle = db.relationship("TransportVehicle")
    route = db.relationship("TransportRoute")


class VehicleMaintenance(BaseModel):
    __tablename__ = "vehicle_maintenance"

    vehicle_id = db.Column(db.Integer, db.ForeignKey("transport_vehicles.id"))
    maintenance_type = db.Column(db.String(40))  # service/repair/tyre/fuel
    description = db.Column(db.String(255))
    cost = db.Column(db.Numeric(10, 2), default=0)
    service_date = db.Column(db.Date)
    next_service_date = db.Column(db.Date)

    vehicle = db.relationship("TransportVehicle")
