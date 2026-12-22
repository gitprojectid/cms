"""Campus network and Wi-Fi management models."""
from app.extensions import db
from app.models.base import BaseModel


class NetworkDevice(BaseModel):
    __tablename__ = "network_devices"

    name = db.Column(db.String(120), nullable=False)
    device_type = db.Column(db.String(40))  # core_switch/distribution_switch/access_switch/router/firewall/wlc/server/ap
    vendor = db.Column(db.String(80))
    model = db.Column(db.String(80))
    serial_number = db.Column(db.String(60))
    management_ip = db.Column(db.String(45), index=True)
    mac_address = db.Column(db.String(30))
    building_id = db.Column(db.Integer, db.ForeignKey("buildings.id"))
    location = db.Column(db.String(150))
    rack_number = db.Column(db.String(20))
    firmware = db.Column(db.String(60))
    software_version = db.Column(db.String(60))
    warranty_until = db.Column(db.Date)
    maintenance_info = db.Column(db.String(255))
    status = db.Column(db.String(20), default="online")  # online/offline/degraded/maintenance
    last_seen = db.Column(db.DateTime)
    cpu_util = db.Column(db.Numeric(5, 2), default=0)
    mem_util = db.Column(db.Numeric(5, 2), default=0)

    interfaces = db.relationship("NetworkInterface", back_populates="device", cascade="all, delete-orphan")
    # NOTE: credentials are stored encrypted / referenced, never exposed to frontend.
    credential_ref = db.Column(db.String(120))


class NetworkInterface(BaseModel):
    __tablename__ = "network_interfaces"

    device_id = db.Column(db.Integer, db.ForeignKey("network_devices.id"), nullable=False)
    name = db.Column(db.String(40))
    interface_type = db.Column(db.String(30))  # ethernet/fiber/sfp/sfp_plus
    speed_mbps = db.Column(db.Integer)
    vlan_id = db.Column(db.Integer, db.ForeignKey("vlans.id"))
    ip_address = db.Column(db.String(45))
    status = db.Column(db.String(20), default="up")
    utilization = db.Column(db.Numeric(5, 2), default=0)

    device = db.relationship("NetworkDevice", back_populates="interfaces")
    vlan = db.relationship("VLAN")


class NetworkLink(BaseModel):
    __tablename__ = "network_links"

    source_device_id = db.Column(db.Integer, db.ForeignKey("network_devices.id"))
    target_device_id = db.Column(db.Integer, db.ForeignKey("network_devices.id"))
    link_type = db.Column(db.String(30), default="uplink")
    medium = db.Column(db.String(20), default="fiber")  # fiber/copper
    bandwidth_mbps = db.Column(db.Integer, default=1000)
    status = db.Column(db.String(20), default="up")

    source_device = db.relationship("NetworkDevice", foreign_keys=[source_device_id])
    target_device = db.relationship("NetworkDevice", foreign_keys=[target_device_id])


class VLAN(BaseModel):
    __tablename__ = "vlans"

    vlan_id = db.Column(db.Integer, nullable=False)
    name = db.Column(db.String(80), nullable=False)
    purpose = db.Column(db.String(60))  # admin/faculty/students/labs/library/guest/cctv/voip/iot/servers/mgmt
    subnet = db.Column(db.String(45))
    gateway = db.Column(db.String(45))
    dhcp_scope = db.Column(db.String(80))

    @property
    def label(self) -> str:
        return f"VLAN {self.vlan_id} - {self.name}"


class Subnet(BaseModel):
    __tablename__ = "subnets"

    network = db.Column(db.String(45))
    mask = db.Column(db.String(45))
    gateway = db.Column(db.String(45))
    vlan_id = db.Column(db.Integer, db.ForeignKey("vlans.id"))
    purpose = db.Column(db.String(80))


class AccessPoint(BaseModel):
    __tablename__ = "access_points"

    name = db.Column(db.String(80))
    device_id = db.Column(db.Integer, db.ForeignKey("network_devices.id"))
    building_id = db.Column(db.Integer, db.ForeignKey("buildings.id"))
    floor = db.Column(db.Integer)
    location = db.Column(db.String(150))
    mac_address = db.Column(db.String(30))
    ssid_id = db.Column(db.Integer, db.ForeignKey("wireless_ssids.id"))
    connected_clients = db.Column(db.Integer, default=0)
    health = db.Column(db.String(20), default="good")

    device = db.relationship("NetworkDevice")
    ssid = db.relationship("WirelessSSID")


class WirelessSSID(BaseModel):
    __tablename__ = "wireless_ssids"

    name = db.Column(db.String(60), nullable=False)
    audience = db.Column(db.String(30))  # student/faculty/staff/lab/guest
    security = db.Column(db.String(40), default="wpa2_enterprise")
    vlan_id = db.Column(db.Integer, db.ForeignKey("vlans.id"))
    is_active = db.Column(db.Boolean, default=True)
    bandwidth_policy_id = db.Column(db.Integer, db.ForeignKey("bandwidth_policies.id"))

    vlan = db.relationship("VLAN")
    bandwidth_policy = db.relationship("BandwidthPolicy")


class BandwidthPolicy(BaseModel):
    __tablename__ = "bandwidth_policies"

    name = db.Column(db.String(80))
    download_kbps = db.Column(db.Integer, default=0)
    upload_kbps = db.Column(db.Integer, default=0)
    device_limit = db.Column(db.Integer, default=2)
    access_schedule = db.Column(db.String(120))


class NetworkUser(BaseModel):
    __tablename__ = "network_users"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    username = db.Column(db.String(80))
    account_type = db.Column(db.String(30))  # student/faculty/staff/guest
    auth_method = db.Column(db.String(30))  # radius/ldap/ad/captive/voucher
    mac_address = db.Column(db.String(30))
    is_active = db.Column(db.Boolean, default=True)
    data_used_mb = db.Column(db.Numeric(12, 2), default=0)
    last_login = db.Column(db.DateTime)


class NetworkAlert(BaseModel):
    __tablename__ = "network_alerts"

    device_id = db.Column(db.Integer, db.ForeignKey("network_devices.id"))
    severity = db.Column(db.String(20), default="warning")  # info/warning/critical
    message = db.Column(db.String(255))
    metric = db.Column(db.String(60))
    value = db.Column(db.String(60))
    is_resolved = db.Column(db.Boolean, default=False)
    resolved_at = db.Column(db.DateTime)

    device = db.relationship("NetworkDevice")


class ConfigurationBackup(BaseModel):
    __tablename__ = "configuration_backups"

    device_id = db.Column(db.Integer, db.ForeignKey("network_devices.id"))
    backup_file = db.Column(db.String(255))
    version = db.Column(db.String(20))
    checksum = db.Column(db.String(80))
    taken_at = db.Column(db.DateTime)
    taken_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    change_note = db.Column(db.Text)

    device = db.relationship("NetworkDevice")
