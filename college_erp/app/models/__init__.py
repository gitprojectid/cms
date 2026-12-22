"""Model package: imports every domain module so SQLAlchemy can configure
all mappers and ``db.create_all()`` can build the full schema.
"""
from app.models.base import BaseModel, SoftDeleteMixin, TimestampMixin, utcnow  # noqa: F401
from app.models.identity import (  # noqa: F401
    AccessLog, AuditLog, LoginSession, Permission, Role, User,
    role_permissions, user_roles,
)
from app.models.institution import (  # noqa: F401
    AcademicYear, Batch, Building, COPOMapping, Campus, Course, CourseOutcome,
    Curriculum, Department, Floor, Institution, Program, ProgramOutcome, Room,
    Section, Semester, Subject, Syllabus,
)
from app.models.students import (  # noqa: F401
    AdmissionDocument, Student, StudentAddress, StudentAdmission,
    StudentCertificate, StudentDocument, StudentEnrollment, StudentGuardian,
    StudentStatusHistory,
)
from app.models.academics import (  # noqa: F401
    Assignment, Attendance, AttendanceCorrection, CourseSubject, Employee,
    FacultySubject, LeaveRequest, Submission, Timetable, TimetablePeriod,
)
from app.models.examinations import (  # noqa: F401
    AnswerBooklet, AnswerSheetBundle, ExamCenter, ExamHall, ExamRegistration,
    ExamSubject, Examination, ExaminerAllocation, HallTicket, Mark,
    QuestionBank, QuestionPaper, Result, RevaluationRequest, SeatingAllocation,
    Transcript,
)
from app.models.finance import (  # noqa: F401
    Budget, Concession, Expense, FeeComponent, FeeStructure, Invoice,
    LedgerEntry, Payment, PaymentTransaction, Receipt, Refund, Scholarship,
    StudentFeeAccount,
)
from app.models.infrastructure import (  # noqa: F401
    Asset, AssetAssignment, InventoryItem, Laboratory, LaboratoryEquipment,
    MaintenanceLog, MaintenanceTicket, PurchaseOrder, PurchaseOrderItem,
    StockTransaction, UtilityRecord, Vendor,
)
from app.models.network import (  # noqa: F401
    AccessPoint, BandwidthPolicy, ConfigurationBackup, NetworkAlert,
    NetworkDevice, NetworkInterface, NetworkLink, NetworkUser, Subnet, VLAN,
    WirelessSSID,
)
from app.models.it_identity import (  # noqa: F401
    DirectorySyncLog, EmailAccount, IdentityProvider, InstitutionalAccount,
    SoftwareLicense, StudentDeviceRecord,
)
from app.models.library import LibraryBook, LibraryCopy, LibraryMember, LibraryTransaction  # noqa: F401
from app.models.hostel import (  # noqa: F401
    HostelAllocation, HostelBlock, HostelLeave, HostelRoom, HostelVisitor, MessRecord,
)
from app.models.transport import (  # noqa: F401
    TransportAllocation, TransportRoute, TransportStop, TransportVehicle,
    VehicleMaintenance, VehicleTrip,
)
from app.models.hr import (  # noqa: F401
    JobApplication, Payroll, Payslip, Recruitment, TrainingRecord,
)
from app.models.placement import (  # noqa: F401
    Company, Internship, PlacementApplication, PlacementDrive, StudentSkill,
)
from app.models.research import (  # noqa: F401
    Patent, Publication, ResearchProject, ResearchProposal,
)
from app.models.accreditation import AccreditationBody, AccreditationRecord, FeedbackRecord  # noqa: F401
from app.models.notifications import (  # noqa: F401
    Announcement, CommunicationLog, HelpdeskTicket, Notification,
    NotificationTemplate, TicketComment,
)
from app.models.security import AccessCard, CCTVReference, GateEntry, SecurityIncident, Visitor  # noqa: F401
from app.models.lms import (  # noqa: F401
    CourseMaterial, ForumPost, ForumThread, OnlineClass, Quiz, QuizAttempt,
    QuizQuestion,
)
from app.models.automation import WorkflowEventLog, WorkflowRule  # noqa: F401
from app.models.campus_apps import (  # noqa: F401
    AutomatedExamEvaluation, CloudFile, CloudFolder, CloudShare,
    DnsQueryLog, ExamModelAnswer, MailAttachment, MailMessage,
    OllamaConfig, OllamaUsageLog, RadiusSession, WebFilterRule,
)

__all__ = ["BaseModel", "SoftDeleteMixin", "TimestampMixin", "utcnow"]
