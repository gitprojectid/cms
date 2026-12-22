"""Resource registry.

Declares every administrable entity as a :class:`ResourceConfig`. The CRUD
factory turns each entry into a real, permission-checked blueprint. Grouping is
used to build the sidebar navigation.
"""
from app.core.crud import ResourceConfig
from app.models import (
    AcademicYear, AccessCard, AccessPoint, AccreditationBody, AccreditationRecord,
    Announcement, AnswerBooklet, AnswerSheetBundle, Asset, AssetAssignment,
    Attendance, AttendanceCorrection, AutomatedExamEvaluation, BandwidthPolicy, Batch, Budget, Building,
    CCTVReference, Campus, CloudFile, CloudFolder, CloudShare, CommunicationLog, Company, Concession,
    ConfigurationBackup, Course, CourseMaterial, CourseOutcome, CourseSubject,
    Curriculum, Department, DirectorySyncLog, DnsQueryLog, EmailAccount, Employee,
    ExamCenter, ExamHall, ExamModelAnswer, ExamRegistration, ExamSubject, Examination,
    ExaminerAllocation, Expense, FacultySubject, FeedbackRecord, FeeComponent,
    FeeStructure, Floor, ForumPost, ForumThread, GateEntry, HallTicket,
    HelpdeskTicket, HostelAllocation, HostelBlock, HostelLeave, HostelRoom,
    HostelVisitor, IdentityProvider, Institution, InstitutionalAccount,
    Internship, InventoryItem, Invoice, JobApplication, Laboratory,
    LaboratoryEquipment, LeaveRequest, LedgerEntry, LibraryBook, LibraryCopy,
    LibraryMember, LibraryTransaction, MailAttachment, MailMessage, MaintenanceLog, MaintenanceTicket, Mark,
    MessRecord, NetworkAlert, NetworkDevice, NetworkInterface, NetworkLink,
    NetworkUser, Notification, NotificationTemplate, OllamaConfig, OllamaUsageLog, OnlineClass, Patent,
    Payment, Payslip, Payroll, Permission, PlacementApplication, PlacementDrive,
    Program, ProgramOutcome, Publication, PurchaseOrder, PurchaseOrderItem,
    QuestionBank, QuestionPaper,
    Quiz, QuizQuestion, RadiusSession, Receipt, Recruitment, Refund, ResearchProject,
    ResearchProposal, Result, RevaluationRequest, Role, Room, Scholarship,
    SeatingAllocation, Section, SecurityIncident, Semester, SoftwareLicense,
    StockTransaction, Student, StudentAddress, StudentCertificate,
    StudentDeviceRecord, StudentDocument, StudentEnrollment, StudentFeeAccount,
    StudentGuardian, StudentSkill, Subject, Subnet, Submission, Syllabus,
    TicketComment, Timetable, TimetablePeriod, TrainingRecord, Transcript,
    TransportAllocation, TransportRoute, TransportStop, TransportVehicle,
    UtilityRecord, VehicleMaintenance, VehicleTrip, Vendor, Visitor, VLAN,
    WebFilterRule, WirelessSSID, WorkflowEventLog, WorkflowRule,
)


def col(label, attr, type_="text"):
    return {"label": label, "attr": attr, "type": type_}


def ff(name, label, type_="text", required=False, options=None):
    return {"name": name, "label": label, "type": type_, "required": required, "options": options}


def opts(model, label_attr="name"):
    def _loader():
        rows = model.query.filter_by(is_deleted=False).order_by(label_attr).limit(1000).all()
        return [(str(r.id), str(getattr(r, label_attr, r.id))) for r in rows]
    return _loader


def student_opts():
    rows = Student.query.filter_by(is_deleted=False).order_by(Student.full_name).limit(1000).all()
    return [(str(s.id), f"{s.admission_number} - {s.full_name}") for s in rows]


def employee_opts():
    rows = Employee.query.filter_by(is_deleted=False).order_by(Employee.full_name).limit(1000).all()
    return [(str(e.id), f"{e.employee_id} - {e.full_name}") for e in rows]


def subject_opts():
    rows = Subject.query.filter_by(is_deleted=False).order_by(Subject.code).limit(1000).all()
    return [(str(s.id), f"{s.code} - {s.name}") for s in rows]


def user_opts():
    from app.models import User
    rows = User.query.filter_by(is_deleted=False).order_by(User.username).limit(1000).all()
    return [(str(u.id), f"{u.username} ({u.full_name})") for u in rows]


STATUS = lambda choices: lambda: choices

RESOURCES: list[ResourceConfig] = []


def reg(cfg: ResourceConfig):
    RESOURCES.append(cfg)
    return cfg


# ===========================================================================
# Institution & academics
# ===========================================================================
reg(ResourceConfig(
    "institutions", Institution, "Institutions", group="Academics", icon="bi-bank",
    columns=[col("Code", "code"), col("Name", "name"), col("City", "city"),
             col("Email domain", "email_domain"), col("Status", "status")],
    form_fields=[ff("name", "Name", required=True), ff("code", "Code", required=True),
                 ff("address", "Address"), ff("city", "City"), ff("state", "State"),
                 ff("pincode", "Pincode"), ff("phone", "Phone"), ff("email", "Email", "email"),
                 ff("website", "Website"), ff("email_domain", "Email domain"),
                 ff("affiliation", "Affiliation"), ff("accreditation", "Accreditation"),
                 ff("established_year", "Established year", "number")],
    search_fields=["name", "code", "city"]))

reg(ResourceConfig(
    "campuses", Campus, "Campuses", group="Academics", icon="bi-geo-alt",
    columns=[col("Name", "name"), col("Code", "code"), col("City", "city")],
    form_fields=[ff("institution_id", "Institution", "select", True, opts(Institution)),
                 ff("name", "Name", required=True), ff("code", "Code"),
                 ff("address", "Address"), ff("city", "City")],
    search_fields=["name", "code"], permission_module="academics"))

reg(ResourceConfig(
    "buildings", Building, "Buildings", group="Infrastructure", icon="bi-building",
    columns=[col("Name", "name"), col("Code", "code"), col("Type", "building_type"),
             col("Floors", "floors_count"), col("Capacity", "capacity"),
             col("Maintenance", "maintenance_status")],
    form_fields=[ff("campus_id", "Campus", "select", False, opts(Campus)),
                 ff("name", "Name", required=True), ff("code", "Code"),
                 ff("building_type", "Type"), ff("floors_count", "Floors", "number"),
                 ff("capacity", "Capacity", "number"), ff("construction_year", "Construction year", "number"),
                 ff("maintenance_status", "Maintenance status")],
    search_fields=["name", "code"], permission_module="infrastructure"))

reg(ResourceConfig(
    "floors", Floor, "Floors", group="Infrastructure", icon="bi-layers",
    columns=[col("Building", "building.name"), col("Number", "number"), col("Name", "name")],
    form_fields=[ff("building_id", "Building", "select", True, opts(Building)),
                 ff("number", "Floor number", "number", True), ff("name", "Name")],
    permission_module="infrastructure"))

reg(ResourceConfig(
    "rooms", Room, "Rooms", group="Infrastructure", icon="bi-door-open",
    columns=[col("Room", "room_number"), col("Building", "building.name"),
             col("Type", "room_type"), col("Capacity", "capacity"),
             col("Available", "is_available")],
    form_fields=[ff("building_id", "Building", "select", False, opts(Building)),
                 ff("floor_id", "Floor", "select", False, opts(Floor, "number")),
                 ff("room_number", "Room number", required=True), ff("room_type", "Type"),
                 ff("capacity", "Capacity", "number"), ff("has_projector", "Projector", "checkbox"),
                 ff("has_ac", "Air conditioning", "checkbox"), ff("network_points", "Network points", "number"),
                 ff("furniture_count", "Furniture count", "number"),
                 ff("is_available", "Available", "checkbox")],
    search_fields=["room_number", "room_type"], permission_module="infrastructure"))

reg(ResourceConfig(
    "departments", Department, "Departments", group="Academics", icon="bi-diagram-3",
    columns=[col("Code", "code"), col("Name", "name"), col("HOD", "hod.full_name"),
             col("Email", "email")],
    form_fields=[ff("institution_id", "Institution", "select", False, opts(Institution)),
                 ff("name", "Name", required=True), ff("code", "Code", required=True),
                 ff("hod_id", "HOD", "select", False, employee_opts),
                 ff("building_id", "Building", "select", False, opts(Building)),
                 ff("email", "Email", "email"), ff("phone", "Phone"),
                 ff("established_year", "Established year", "number")],
    search_fields=["name", "code"], permission_module="academics"))

reg(ResourceConfig(
    "programs", Program, "Programs", group="Academics", icon="bi-mortarboard",
    columns=[col("Code", "code"), col("Name", "name"), col("Level", "level"),
             col("Department", "department.name")],
    form_fields=[ff("department_id", "Department", "select", False, opts(Department)),
                 ff("name", "Name", required=True), ff("code", "Code"), ff("level", "Level")],
    search_fields=["name", "code"], permission_module="academics"))

reg(ResourceConfig(
    "courses", Course, "Courses", group="Academics", icon="bi-journal-bookmark",
    columns=[col("Code", "code"), col("Name", "name"), col("Degree", "degree_type"),
             col("Semesters", "total_semesters"), col("Intake", "intake"),
             col("Department", "department.code")],
    form_fields=[ff("department_id", "Department", "select", False, opts(Department)),
                 ff("program_id", "Program", "select", False, opts(Program)),
                 ff("code", "Code", required=True), ff("name", "Name", required=True),
                 ff("degree_type", "Degree type"), ff("duration_years", "Duration (years)", "number"),
                 ff("total_semesters", "Total semesters", "number"),
                 ff("total_credits", "Total credits", "number"), ff("intake", "Intake", "number"),
                 ff("regulation", "Regulation"), ff("description", "Description", "textarea")],
    search_fields=["name", "code"], permission_module="academics"))

reg(ResourceConfig(
    "academic-years", AcademicYear, "Academic years", group="Academics", icon="bi-calendar-range",
    columns=[col("Name", "name"), col("Start", "start_date"), col("End", "end_date"),
             col("Current", "is_current")],
    form_fields=[ff("name", "Name", required=True), ff("start_date", "Start date", "date"),
                 ff("end_date", "End date", "date"), ff("is_current", "Current", "checkbox")],
    search_fields=["name"], permission_module="academics"))

reg(ResourceConfig(
    "semesters", Semester, "Semesters", group="Academics", icon="bi-calendar3",
    columns=[col("Number", "number"), col("Name", "name"),
             col("Academic year", "academic_year.name"), col("Current", "is_current")],
    form_fields=[ff("academic_year_id", "Academic year", "select", False, opts(AcademicYear)),
                 ff("number", "Number", "number", True), ff("name", "Name"),
                 ff("start_date", "Start date", "date"), ff("end_date", "End date", "date"),
                 ff("is_current", "Current", "checkbox")],
    permission_module="academics"))

reg(ResourceConfig(
    "batches", Batch, "Batches", group="Academics", icon="bi-collection",
    columns=[col("Name", "name"), col("Course", "course.code"),
             col("Start", "start_year"), col("End", "end_year"),
             col("Current sem", "current_semester")],
    form_fields=[ff("course_id", "Course", "select", False, opts(Course, "code")),
                 ff("name", "Name", required=True), ff("start_year", "Start year", "number"),
                 ff("end_year", "End year", "number"), ff("current_semester", "Current semester", "number")],
    search_fields=["name"], permission_module="academics"))

reg(ResourceConfig(
    "sections", Section, "Sections", group="Academics", icon="bi-grid-3x3",
    columns=[col("Batch", "batch.name"), col("Section", "name"), col("Semester", "semester_number"),
             col("Strength", "strength"), col("Advisor", "class_advisor.full_name")],
    form_fields=[ff("batch_id", "Batch", "select", False, opts(Batch)),
                 ff("name", "Name", required=True), ff("semester_number", "Semester", "number"),
                 ff("strength", "Strength", "number"),
                 ff("class_advisor_id", "Class advisor", "select", False, employee_opts),
                 ff("room_id", "Room", "select", False, opts(Room, "room_number"))],
    permission_module="academics"))

reg(ResourceConfig(
    "subjects", Subject, "Subjects", group="Academics", icon="bi-book",
    columns=[col("Code", "code"), col("Name", "name"), col("Sem", "semester_number"),
             col("Credits", "credits"), col("Type", "subject_type"),
             col("Course", "course.code")],
    form_fields=[ff("course_id", "Course", "select", False, opts(Course, "code")),
                 ff("department_id", "Department", "select", False, opts(Department)),
                 ff("code", "Code", required=True), ff("name", "Name", required=True),
                 ff("semester_number", "Semester", "number"), ff("credits", "Credits", "number"),
                 ff("subject_type", "Type", "select", False,
                    [("core", "Core"), ("elective", "Elective"), ("lab", "Laboratory"),
                     ("project", "Project")]),
                 ff("theory_hours", "Theory hours", "number"), ff("practical_hours", "Practical hours", "number"),
                 ff("internal_max", "Internal max", "number"), ff("external_max", "External max", "number"),
                 ff("pass_mark", "Pass mark", "number"), ff("prerequisite", "Prerequisite")],
    search_fields=["name", "code"], permission_module="academics"))

reg(ResourceConfig(
    "curriculum", Curriculum, "Curriculum", group="Academics", icon="bi-diagram-2",
    columns=[col("Course", "course.code"), col("Regulation", "regulation"),
             col("Version", "version"), col("Effective from", "effective_from")],
    form_fields=[ff("course_id", "Course", "select", False, opts(Course, "code")),
                 ff("regulation", "Regulation"), ff("version", "Version"),
                 ff("effective_from", "Effective from", "date"),
                 ff("description", "Description", "textarea")],
    permission_module="academics"))

reg(ResourceConfig(
    "syllabus", Syllabus, "Syllabus", group="Academics", icon="bi-list-check",
    columns=[col("Subject", "subject.code"), col("Unit", "unit_number"), col("Title", "title"),
             col("Hours", "hours"), col("Completion %", "completion_percent")],
    form_fields=[ff("subject_id", "Subject", "select", True, subject_opts),
                 ff("unit_number", "Unit", "number"), ff("title", "Title"),
                 ff("content", "Content", "textarea"), ff("hours", "Hours", "number"),
                 ff("completion_percent", "Completion %", "number")],
    permission_module="academics"))

reg(ResourceConfig(
    "course-outcomes", CourseOutcome, "Course outcomes", group="Academics", icon="bi-bullseye",
    columns=[col("Subject", "subject.code"), col("Code", "code"), col("Description", "description")],
    form_fields=[ff("subject_id", "Subject", "select", True, subject_opts),
                 ff("code", "Code"), ff("description", "Description", "textarea")],
    permission_module="academics"))

reg(ResourceConfig(
    "program-outcomes", ProgramOutcome, "Program outcomes", group="Academics", icon="bi-bullseye",
    columns=[col("Course", "course.code"), col("Code", "code"), col("Description", "description")],
    form_fields=[ff("course_id", "Course", "select", True, opts(Course, "code")),
                 ff("code", "Code"), ff("description", "Description", "textarea")],
    permission_module="academics"))


# ===========================================================================
# Students
# ===========================================================================
reg(ResourceConfig(
    "students", Student, "Students", group="Students", icon="bi-people",
    columns=[col("Admission no", "admission_number"), col("Name", "full_name"),
             col("Course", "course.code"), col("Sem", "current_semester"),
             col("Status", "lifecycle_status"), col("Phone", "phone")],
    form_fields=[ff("admission_number", "Admission number", required=True),
                 ff("registration_number", "Registration number"),
                 ff("university_reg_number", "University reg. number"),
                 ff("full_name", "Full name", required=True), ff("date_of_birth", "Date of birth", "date"),
                 ff("gender", "Gender", "select", False, [("Male", "Male"), ("Female", "Female"), ("Other", "Other")]),
                 ff("blood_group", "Blood group"), ff("email", "Email", "email"), ff("phone", "Phone"),
                 ff("department_id", "Department", "select", False, opts(Department)),
                 ff("course_id", "Course", "select", False, opts(Course, "code")),
                 ff("batch_id", "Batch", "select", False, opts(Batch)),
                 ff("section_id", "Section", "select", False, opts(Section)),
                 ff("current_year", "Current year", "number"), ff("current_semester", "Current semester", "number"),
                 ff("roll_number", "Roll number"), ff("admission_date", "Admission date", "date"),
                 ff("category", "Category"), ff("quota", "Quota"),
                 ff("lifecycle_status", "Lifecycle status", "select", False,
                    [("applicant", "Applicant"), ("admitted", "Admitted"), ("active", "Active"),
                     ("on_leave", "On leave"), ("suspended", "Suspended"), ("graduated", "Graduated"),
                     ("transferred", "Transferred"), ("withdrawn", "Withdrawn"), ("alumni", "Alumni")]),
                 ff("emergency_contact", "Emergency contact"),
                 ff("is_hosteller", "Hosteller", "checkbox"), ff("uses_transport", "Uses transport", "checkbox")],
    search_fields=["full_name", "admission_number", "registration_number", "email"],
    filter_fields={"lifecycle_status": STATUS([("active", "Active"), ("graduated", "Graduated"),
                                               ("alumni", "Alumni"), ("on_leave", "On leave")])},
    permission_module="students"))

reg(ResourceConfig(
    "student-guardians", StudentGuardian, "Guardians", group="Students", icon="bi-person-lines-fill",
    columns=[col("Student", "student.full_name"), col("Name", "name"), col("Relation", "relation"),
             col("Phone", "phone")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("name", "Name", required=True), ff("relation", "Relation"),
                 ff("occupation", "Occupation"), ff("phone", "Phone"), ff("email", "Email", "email"),
                 ff("annual_income", "Annual income", "number"), ff("is_primary", "Primary", "checkbox")],
    permission_module="students"))

reg(ResourceConfig(
    "student-addresses", StudentAddress, "Addresses", group="Students", icon="bi-geo",
    columns=[col("Student", "student.full_name"), col("Type", "address_type"), col("City", "city"),
             col("State", "state"), col("Pincode", "pincode")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("address_type", "Type"), ff("line1", "Line 1"), ff("line2", "Line 2"),
                 ff("city", "City"), ff("state", "State"), ff("pincode", "Pincode"),
                 ff("country", "Country")],
    permission_module="students"))

reg(ResourceConfig(
    "student-documents", StudentDocument, "Student documents", group="Students", icon="bi-file-earmark",
    columns=[col("Student", "student.full_name"), col("Type", "document_type"), col("Title", "title"),
             col("Verified", "is_verified")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("document_type", "Type"), ff("title", "Title"), ff("file_path", "File path"),
                 ff("is_verified", "Verified", "checkbox")],
    permission_module="students"))

reg(ResourceConfig(
    "student-enrollments", StudentEnrollment, "Enrollments", group="Students", icon="bi-journal-check",
    columns=[col("Student", "student.full_name"), col("Semester", "semester_number"),
             col("Academic year", "academic_year.name"), col("Current", "is_current")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("academic_year_id", "Academic year", "select", False, opts(AcademicYear)),
                 ff("semester_number", "Semester", "number"),
                 ff("course_id", "Course", "select", False, opts(Course, "code")),
                 ff("section_id", "Section", "select", False, opts(Section)),
                 ff("enrolled_on", "Enrolled on", "date"), ff("is_current", "Current", "checkbox")],
    permission_module="students"))

reg(ResourceConfig(
    "student-certificates", StudentCertificate, "Certificates", group="Students", icon="bi-award",
    columns=[col("Student", "student.full_name"), col("Type", "certificate_type"),
             col("Number", "certificate_number"), col("Status", "status")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("certificate_type", "Type"), ff("certificate_number", "Number"),
                 ff("purpose", "Purpose"), ff("issued_date", "Issued date", "date"),
                 ff("status", "Status")],
    permission_module="students"))


# ===========================================================================
# Faculty / HR
# ===========================================================================
reg(ResourceConfig(
    "employees", Employee, "Faculty & staff", group="Faculty", icon="bi-person-badge",
    columns=[col("Employee ID", "employee_id"), col("Name", "full_name"),
             col("Department", "department.code"), col("Designation", "designation"),
             col("Type", "employment_type"), col("Teaching", "is_teaching")],
    form_fields=[ff("employee_id", "Employee ID", required=True), ff("full_name", "Full name", required=True),
                 ff("department_id", "Department", "select", False, opts(Department)),
                 ff("designation", "Designation"),
                 ff("is_teaching", "Teaching staff", "checkbox"),
                 ff("employment_type", "Employment type"),
                 ff("qualification", "Qualification"), ff("specialization", "Specialization"),
                 ff("experience_years", "Experience (years)", "number"),
                 ff("joining_date", "Joining date", "date"), ff("date_of_birth", "Date of birth", "date"),
                 ff("gender", "Gender"), ff("email", "Email", "email"), ff("phone", "Phone"),
                 ff("address", "Address", "textarea"), ff("basic_salary", "Basic salary", "number"),
                 ff("bank_account", "Bank account"), ff("bank_name", "Bank name"), ff("ifsc_code", "IFSC"),
                 ff("pan_number", "PAN"), ff("pf_number", "PF number"),
                 ff("max_weekly_hours", "Max weekly hours", "number")],
    search_fields=["full_name", "employee_id", "designation"],
    filter_fields={"department_id": opts(Department), "is_teaching": [("1", "Teaching"), ("0", "Non-teaching")]},
    permission_module="faculty"))

reg(ResourceConfig(
    "faculty-subjects", FacultySubject, "Subject allocation", group="Faculty", icon="bi-person-workspace",
    columns=[col("Faculty", "employee.full_name"), col("Subject", "subject.code"),
             col("Section", "section.name"), col("Academic year", "academic_year.name")],
    form_fields=[ff("employee_id", "Faculty", "select", True, employee_opts),
                 ff("subject_id", "Subject", "select", True, subject_opts),
                 ff("section_id", "Section", "select", False, opts(Section)),
                 ff("academic_year_id", "Academic year", "select", False, opts(AcademicYear)),
                 ff("is_primary", "Primary", "checkbox")],
    permission_module="faculty"))

reg(ResourceConfig(
    "leave-requests", LeaveRequest, "Leave requests", group="HR", icon="bi-calendar-x",
    columns=[col("Type", "leave_type"), col("Employee", "employee.full_name"),
             col("Student", "student.full_name"), col("From", "from_date"), col("To", "to_date"),
             col("Status", "status")],
    form_fields=[ff("employee_id", "Employee", "select", False, employee_opts),
                 ff("student_id", "Student", "select", False, student_opts),
                 ff("leave_type", "Leave type"), ff("from_date", "From", "date"),
                 ff("to_date", "To", "date"), ff("reason", "Reason", "textarea"),
                 ff("status", "Status", "select", False,
                    [("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected")])],
    search_fields=["leave_type", "reason"], permission_module="hr"))

reg(ResourceConfig(
    "payroll", Payroll, "Payroll", group="HR", icon="bi-cash-stack",
    columns=[col("Employee", "employee.full_name"), col("Month", "month"), col("Year", "year"),
             col("Gross", "gross"), col("Net pay", "net_pay"), col("Status", "status")],
    form_fields=[ff("employee_id", "Employee", "select", True, employee_opts),
                 ff("month", "Month", "number"), ff("year", "Year", "number"),
                 ff("basic", "Basic", "number"), ff("hra", "HRA", "number"), ff("da", "DA", "number"),
                 ff("allowances", "Allowances", "number"), ff("deductions", "Deductions", "number"),
                 ff("pf", "PF", "number"), ff("esi", "ESI", "number"),
                 ff("professional_tax", "Professional tax", "number"), ff("income_tax", "Income tax", "number"),
                 ff("gross", "Gross", "number"), ff("net_pay", "Net pay", "number"),
                 ff("status", "Status"), ff("paid_on", "Paid on", "date")],
    permission_module="hr"))

reg(ResourceConfig(
    "payslips", Payslip, "Payslips", group="HR", icon="bi-receipt-cutoff",
    columns=[col("Number", "payslip_number"), col("Employee", "employee.full_name"),
             col("Issued", "issued_on")],
    form_fields=[ff("payroll_id", "Payroll", "select", False, opts(Payroll)),
                 ff("employee_id", "Employee", "select", True, employee_opts),
                 ff("payslip_number", "Number"), ff("file_path", "File path"),
                 ff("issued_on", "Issued on", "date")],
    permission_module="hr"))

reg(ResourceConfig(
    "recruitments", Recruitment, "Recruitment", group="HR", icon="bi-megaphone",
    columns=[col("Position", "position"), col("Department", "department.name"),
             col("Vacancies", "vacancies"), col("Status", "status")],
    form_fields=[ff("position", "Position", required=True),
                 ff("department_id", "Department", "select", False, opts(Department)),
                 ff("vacancies", "Vacancies", "number"), ff("qualification", "Qualification"),
                 ff("posted_on", "Posted on", "date"), ff("closing_date", "Closing date", "date"),
                 ff("status", "Status")],
    permission_module="hr"))

reg(ResourceConfig(
    "job-applications", JobApplication, "Job applications", group="HR", icon="bi-file-person",
    columns=[col("Applicant", "applicant_name"), col("Recruitment", "recruitment.position"),
             col("Experience", "experience_years"), col("Status", "status")],
    form_fields=[ff("recruitment_id", "Recruitment", "select", False, opts(Recruitment, "position")),
                 ff("applicant_name", "Applicant name", required=True), ff("email", "Email", "email"),
                 ff("phone", "Phone"), ff("qualification", "Qualification"),
                 ff("experience_years", "Experience (years)", "number"),
                 ff("interview_date", "Interview date", "datetime-local"), ff("status", "Status")],
    permission_module="hr"))

reg(ResourceConfig(
    "training-records", TrainingRecord, "Training", group="HR", icon="bi-easel",
    columns=[col("Employee", "employee.full_name"), col("Title", "title"), col("Provider", "provider"),
             col("Status", "status")],
    form_fields=[ff("employee_id", "Employee", "select", True, employee_opts),
                 ff("title", "Title"), ff("provider", "Provider"), ff("from_date", "From", "date"),
                 ff("to_date", "To", "date"), ff("status", "Status")],
    permission_module="hr"))


# ===========================================================================
# Attendance & timetable
# ===========================================================================
reg(ResourceConfig(
    "attendance", Attendance, "Attendance records", group="Attendance", icon="bi-calendar-check",
    columns=[col("Date", "attendance_date"), col("Student", "student.full_name"),
             col("Subject", "subject.code"), col("Period", "period.name"), col("Status", "status"),
             col("Method", "method")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("subject_id", "Subject", "select", False, subject_opts),
                 ff("section_id", "Section", "select", False, opts(Section)),
                 ff("attendance_date", "Date", "date", True),
                 ff("period_id", "Period", "select", False, opts(TimetablePeriod)),
                 ff("status", "Status", "select", False,
                    [("present", "Present"), ("absent", "Absent"), ("late", "Late"),
                     ("od", "On duty"), ("medical_leave", "Medical leave")]),
                 ff("method", "Method"), ff("remarks", "Remarks")],
    search_fields=[], permission_module="attendance"))

reg(ResourceConfig(
    "attendance-corrections", AttendanceCorrection, "Attendance corrections", group="Attendance",
    icon="bi-pencil-square",
    columns=[col("Attendance", "attendance_id"), col("From", "old_status"), col("To", "new_status"),
             col("Reason", "reason"), col("Status", "status")],
    form_fields=[ff("attendance_id", "Attendance", "select", True, opts(Attendance)),
                 ff("old_status", "Old status"), ff("new_status", "New status"),
                 ff("reason", "Reason", "textarea"), ff("status", "Status")],
    permission_module="attendance"))

reg(ResourceConfig(
    "timetable-periods", TimetablePeriod, "Periods", group="Timetable", icon="bi-clock",
    columns=[col("Name", "name"), col("Start", "start_time"), col("End", "end_time"),
             col("Order", "order"), col("Break", "is_break")],
    form_fields=[ff("name", "Name", required=True), ff("start_time", "Start time"),
                 ff("end_time", "End time"), ff("order", "Order", "number"),
                 ff("is_break", "Break", "checkbox")],
    permission_module="timetable"))

reg(ResourceConfig(
    "timetables", Timetable, "Timetable entries", group="Timetable", icon="bi-table",
    columns=[col("Day", "day_of_week"), col("Period", "period.name"), col("Section", "section.name"),
             col("Subject", "subject.code"), col("Faculty", "employee.full_name"), col("Room", "room.room_number")],
    form_fields=[ff("section_id", "Section", "select", True, opts(Section)),
                 ff("subject_id", "Subject", "select", True, subject_opts),
                 ff("employee_id", "Faculty", "select", False, employee_opts),
                 ff("room_id", "Room", "select", False, opts(Room, "room_number")),
                 ff("period_id", "Period", "select", True, opts(TimetablePeriod)),
                 ff("academic_year_id", "Academic year", "select", False, opts(AcademicYear)),
                 ff("day_of_week", "Day (1=Mon)", "number"), ff("is_lab", "Laboratory", "checkbox"),
                 ff("is_special", "Special class", "checkbox")],
    permission_module="timetable"))


# ===========================================================================
# Examinations & results
# ===========================================================================
reg(ResourceConfig(
    "examinations", Examination, "Examinations", group="Examinations", icon="bi-file-earmark-text",
    columns=[col("Name", "name"), col("Type", "exam_type"), col("Semester", "semester_number"),
             col("Start", "start_date"), col("Published", "is_published")],
    form_fields=[ff("name", "Name", required=True), ff("exam_type", "Type"),
                 ff("academic_year_id", "Academic year", "select", False, opts(AcademicYear)),
                 ff("semester_number", "Semester", "number"), ff("start_date", "Start", "date"),
                 ff("end_date", "End", "date"), ff("registration_deadline", "Registration deadline", "date"),
                 ff("exam_fee", "Exam fee", "number"), ff("is_published", "Published", "checkbox"),
                 ff("instructions", "Instructions", "textarea")],
    search_fields=["name"], permission_module="examinations"))

reg(ResourceConfig(
    "exam-subjects", ExamSubject, "Exam subjects", group="Examinations", icon="bi-list-ol",
    columns=[col("Exam", "examination.name"), col("Subject", "subject.code"), col("Date", "exam_date"),
             col("Session", "session"), col("Max", "max_marks")],
    form_fields=[ff("examination_id", "Examination", "select", True, opts(Examination)),
                 ff("subject_id", "Subject", "select", True, subject_opts),
                 ff("exam_date", "Date", "date"), ff("session", "Session", "select", False,
                                                     [("FN", "Forenoon"), ("AN", "Afternoon")]),
                 ff("start_time", "Start time"), ff("end_time", "End time"),
                 ff("max_marks", "Max marks", "number"), ff("pass_mark", "Pass mark", "number"),
                 ff("hall_id", "Hall", "select", False, opts(ExamHall)),
                 ff("chief_invigilator_id", "Chief invigilator", "select", False, employee_opts)],
    permission_module="examinations"))

reg(ResourceConfig(
    "exam-centers", ExamCenter, "Exam centres", group="Examinations", icon="bi-building-check",
    columns=[col("Name", "name"), col("Code", "code"), col("Capacity", "capacity")],
    form_fields=[ff("name", "Name", required=True), ff("code", "Code"), ff("address", "Address"),
                 ff("capacity", "Capacity", "number")],
    permission_module="examinations"))

reg(ResourceConfig(
    "exam-halls", ExamHall, "Exam halls", group="Examinations", icon="bi-door-closed",
    columns=[col("Name", "name"), col("Center", "center.name"), col("Capacity", "capacity")],
    form_fields=[ff("center_id", "Center", "select", False, opts(ExamCenter)),
                 ff("room_id", "Room", "select", False, opts(Room, "room_number")),
                 ff("name", "Name"), ff("capacity", "Capacity", "number"),
                 ff("rows", "Rows", "number"), ff("columns", "Columns", "number")],
    permission_module="examinations"))

reg(ResourceConfig(
    "exam-registrations", ExamRegistration, "Exam registrations", group="Examinations", icon="bi-clipboard-check",
    columns=[col("Exam", "examination.name"), col("Student", "student.full_name"),
             col("Eligible", "is_eligible"), col("Status", "status")],
    form_fields=[ff("examination_id", "Examination", "select", True, opts(Examination)),
                 ff("student_id", "Student", "select", True, student_opts),
                 ff("registered_on", "Registered on", "date"), ff("fee_paid", "Fee paid", "number"),
                 ff("is_eligible", "Eligible", "checkbox"), ff("eligibility_notes", "Notes"),
                 ff("status", "Status")],
    permission_module="examinations"))

reg(ResourceConfig(
    "seating-allocations", SeatingAllocation, "Seating", group="Examinations", icon="bi-grid",
    columns=[col("Student", "student.full_name"), col("Hall", "hall.name"), col("Seat", "seat_number")],
    form_fields=[ff("exam_subject_id", "Exam subject", "select", False, opts(ExamSubject)),
                 ff("student_id", "Student", "select", True, student_opts),
                 ff("hall_id", "Hall", "select", False, opts(ExamHall)),
                 ff("seat_number", "Seat number"), ff("row_no", "Row", "number"),
                 ff("column_no", "Column", "number")],
    permission_module="examinations"))

reg(ResourceConfig(
    "question-banks", QuestionBank, "Question bank", group="Examinations", icon="bi-question-square",
    columns=[col("Subject", "subject.code"), col("Unit", "unit_number"), col("Type", "question_type"),
             col("Difficulty", "difficulty"), col("Marks", "marks")],
    form_fields=[ff("subject_id", "Subject", "select", True, subject_opts),
                 ff("unit_number", "Unit", "number"), ff("question_text", "Question", "textarea", True),
                 ff("question_type", "Type"), ff("difficulty", "Difficulty"),
                 ff("bloom_level", "Bloom level"), ff("marks", "Marks", "number"),
                 ff("answer_text", "Answer", "textarea")],
    search_fields=["question_text"], permission_module="examinations"))

reg(ResourceConfig(
    "question-papers", QuestionPaper, "Question papers", group="Examinations", icon="bi-file-lock",
    columns=[col("Title", "title"), col("Subject", "subject.code"), col("Version", "version"),
             col("Status", "status"), col("Confidential", "is_confidential")],
    form_fields=[ff("examination_id", "Examination", "select", False, opts(Examination)),
                 ff("subject_id", "Subject", "select", False, subject_opts),
                 ff("title", "Title"), ff("version", "Version", "number"),
                 ff("total_marks", "Total marks", "number"), ff("duration_minutes", "Duration (min)", "number"),
                 ff("sections_json", "Structure (JSON)", "textarea"), ff("status", "Status"),
                 ff("is_confidential", "Confidential", "checkbox")],
    permission_module="examinations"))

reg(ResourceConfig(
    "answer-booklets", AnswerBooklet, "Answer booklets", group="Examinations", icon="bi-file-text",
    columns=[col("Booklet", "booklet_number"), col("Student", "student.full_name"),
             col("Anonymous code", "anonymous_code"), col("Status", "status")],
    form_fields=[ff("exam_subject_id", "Exam subject", "select", False, opts(ExamSubject)),
                 ff("booklet_number", "Booklet number"), ff("barcode", "Barcode"),
                 ff("student_id", "Student", "select", False, student_opts),
                 ff("anonymous_code", "Anonymous code"), ff("status", "Status")],
    permission_module="examinations"))

reg(ResourceConfig(
    "answer-sheet-bundles", AnswerSheetBundle, "Answer bundles", group="Examinations", icon="bi-box-seam",
    columns=[col("Bundle", "bundle_number"), col("Subject", "exam_subject.id"),
             col("Count", "booklet_count"), col("Status", "status")],
    form_fields=[ff("bundle_number", "Bundle number"), ff("exam_subject_id", "Exam subject", "select", False, opts(ExamSubject)),
                 ff("center_id", "Center", "select", False, opts(ExamCenter)),
                 ff("booklet_count", "Booklet count", "number"), ff("status", "Status")],
    permission_module="examinations"))

reg(ResourceConfig(
    "examiner-allocations", ExaminerAllocation, "Examiners", group="Examinations", icon="bi-person-check",
    columns=[col("Exam subject", "exam_subject.id"), col("Examiner", "examiner.full_name"),
             col("Role", "role"), col("Valuation", "valuation_type")],
    form_fields=[ff("exam_subject_id", "Exam subject", "select", False, opts(ExamSubject)),
                 ff("examiner_id", "Examiner", "select", True, employee_opts),
                 ff("role", "Role"), ff("valuation_type", "Valuation type"),
                 ff("assigned_on", "Assigned on", "date"), ff("status", "Status")],
    permission_module="examinations"))

reg(ResourceConfig(
    "marks", Mark, "Marks", group="Results", icon="bi-123",
    columns=[col("Student", "student.full_name"), col("Subject", "subject.code"),
             col("Type", "assessment_type"), col("Marks", "marks_obtained"), col("Approved", "is_approved")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("subject_id", "Subject", "select", True, subject_opts),
                 ff("examination_id", "Examination", "select", False, opts(Examination)),
                 ff("assessment_type", "Assessment type"), ff("marks_obtained", "Marks obtained", "number"),
                 ff("max_marks", "Max marks", "number"), ff("is_approved", "Approved", "checkbox")],
    permission_module="results"))

reg(ResourceConfig(
    "results", Result, "Results", group="Results", icon="bi-clipboard-data",
    columns=[col("Student", "student.full_name"), col("Subject", "subject.code"),
             col("Total", "total_marks"), col("Grade", "grade"), col("Credits", "credits"),
             col("Pass", "is_pass")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("subject_id", "Subject", "select", True, subject_opts),
                 ff("examination_id", "Examination", "select", False, opts(Examination)),
                 ff("internal_marks", "Internal", "number"), ff("external_marks", "External", "number"),
                 ff("practical_marks", "Practical", "number"), ff("total_marks", "Total", "number"),
                 ff("max_marks", "Max", "number"), ff("grade", "Grade"), ff("grade_point", "Grade point", "number"),
                 ff("credits", "Credits", "number"), ff("is_pass", "Pass", "checkbox"),
                 ff("is_published", "Published", "checkbox")],
    permission_module="results"))

reg(ResourceConfig(
    "transcripts", Transcript, "Transcripts", group="Results", icon="bi-file-earmark-medical",
    columns=[col("Student", "student.full_name"), col("Number", "transcript_number"),
             col("CGPA", "cgpa"), col("Status", "status")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("transcript_number", "Number"), ff("cgpa", "CGPA", "number"),
                 ff("total_credits", "Total credits", "number"), ff("issued_on", "Issued on", "date"),
                 ff("status", "Status")],
    permission_module="results"))

reg(ResourceConfig(
    "revaluation-requests", RevaluationRequest, "Revaluation", group="Results", icon="bi-arrow-repeat",
    columns=[col("Student", "student.full_name"), col("Type", "request_type"),
             col("Status", "status"), col("Revised", "revised_marks")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("result_id", "Result", "select", False, opts(Result)),
                 ff("request_type", "Type"), ff("reason", "Reason", "textarea"),
                 ff("fee_paid", "Fee paid", "number"), ff("status", "Status"),
                 ff("revised_marks", "Revised marks", "number")],
    permission_module="results"))


# ===========================================================================
# Fees & finance
# ===========================================================================
reg(ResourceConfig(
    "fee-structures", FeeStructure, "Fee structures", group="Fees", icon="bi-cash-coin",
    columns=[col("Name", "name"), col("Course", "course.code"), col("Semester", "semester_number"),
             col("Category", "category"), col("Total", "total_amount")],
    form_fields=[ff("name", "Name", required=True),
                 ff("course_id", "Course", "select", False, opts(Course, "code")),
                 ff("department_id", "Department", "select", False, opts(Department)),
                 ff("batch_id", "Batch", "select", False, opts(Batch)),
                 ff("academic_year_id", "Academic year", "select", False, opts(AcademicYear)),
                 ff("semester_number", "Semester", "number"), ff("category", "Category"),
                 ff("total_amount", "Total amount", "number"), ff("installments", "Installments", "number")],
    permission_module="fees"))

reg(ResourceConfig(
    "fee-components", FeeComponent, "Fee components", group="Fees", icon="bi-list-ul",
    columns=[col("Structure", "fee_structure.name"), col("Name", "name"), col("Category", "category"),
             col("Amount", "amount")],
    form_fields=[ff("fee_structure_id", "Fee structure", "select", True, opts(FeeStructure)),
                 ff("name", "Name", required=True), ff("category", "Category"),
                 ff("amount", "Amount", "number"), ff("is_refundable", "Refundable", "checkbox"),
                 ff("due_date", "Due date", "date")],
    permission_module="fees"))

reg(ResourceConfig(
    "invoices", Invoice, "Invoices", group="Fees", icon="bi-receipt",
    columns=[col("Invoice", "invoice_number"), col("Student", "student.full_name"),
             col("Amount", "amount"), col("Paid", "paid_amount"), col("Status", "status")],
    form_fields=[ff("invoice_number", "Invoice number"), ff("student_id", "Student", "select", True, student_opts),
                 ff("academic_year_id", "Academic year", "select", False, opts(AcademicYear)),
                 ff("semester_number", "Semester", "number"), ff("description", "Description"),
                 ff("amount", "Amount", "number"), ff("paid_amount", "Paid", "number"),
                 ff("due_date", "Due date", "date"), ff("late_fee", "Late fee", "number"),
                 ff("status", "Status")],
    permission_module="fees"))

reg(ResourceConfig(
    "payments", Payment, "Payments", group="Fees", icon="bi-credit-card",
    columns=[col("Receipt", "receipt_number"), col("Student", "student.full_name"),
             col("Amount", "amount"), col("Method", "method"), col("Status", "status")],
    form_fields=[ff("receipt_number", "Receipt number"), ff("student_id", "Student", "select", True, student_opts),
                 ff("invoice_id", "Invoice", "select", False, opts(Invoice)),
                 ff("amount", "Amount", "number"), ff("method", "Method"),
                 ff("transaction_ref", "Transaction ref"), ff("paid_on", "Paid on", "datetime-local"),
                 ff("remarks", "Remarks"), ff("status", "Status")],
    permission_module="fees", can_create=False, intro="Use the fee counter to record payments (auto receipt)."))

reg(ResourceConfig(
    "receipts", Receipt, "Receipts", group="Fees", icon="bi-file-earmark-check",
    columns=[col("Receipt", "receipt_number"), col("Student", "student.full_name"),
             col("Amount", "amount"), col("Cancelled", "is_cancelled")],
    form_fields=[ff("receipt_number", "Receipt number"), ff("student_id", "Student", "select", False, student_opts),
                 ff("amount", "Amount", "number"), ff("issued_on", "Issued on", "datetime-local"),
                 ff("is_cancelled", "Cancelled", "checkbox"), ff("cancel_reason", "Cancel reason")],
    permission_module="fees"))

reg(ResourceConfig(
    "refunds", Refund, "Refunds", group="Fees", icon="bi-arrow-counterclockwise",
    columns=[col("Student", "student.full_name"), col("Amount", "amount"), col("Reason", "reason"),
             col("Status", "status")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("payment_id", "Payment", "select", False, opts(Payment)),
                 ff("amount", "Amount", "number"), ff("reason", "Reason", "textarea"),
                 ff("status", "Status")],
    permission_module="fees"))

reg(ResourceConfig(
    "scholarships", Scholarship, "Scholarships", group="Fees", icon="bi-mortarboard",
    columns=[col("Student", "student.full_name"), col("Name", "name"), col("Amount", "amount"),
             col("Status", "status")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("name", "Name"), ff("provider", "Provider"), ff("amount", "Amount", "number"),
                 ff("academic_year_id", "Academic year", "select", False, opts(AcademicYear)),
                 ff("status", "Status"), ff("disbursed_on", "Disbursed on", "date")],
    permission_module="fees"))

reg(ResourceConfig(
    "concessions", Concession, "Concessions", group="Fees", icon="bi-percent",
    columns=[col("Student", "student.full_name"), col("Type", "concession_type"),
             col("Amount", "amount"), col("Percent", "percent")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("concession_type", "Type"), ff("amount", "Amount", "number"),
                 ff("percent", "Percent", "number"), ff("reason", "Reason", "textarea")],
    permission_module="fees"))

reg(ResourceConfig(
    "student-fee-accounts", StudentFeeAccount, "Fee accounts", group="Fees", icon="bi-wallet2",
    columns=[col("Student", "student.full_name"), col("Total", "total_fee"), col("Paid", "total_paid"),
             col("Balance", "balance"), col("Cleared", "is_cleared")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("total_fee", "Total fee", "number"), ff("total_paid", "Total paid", "number"),
                 ff("total_concession", "Concession", "number"), ff("balance", "Balance", "number"),
                 ff("is_cleared", "Cleared", "checkbox")],
    permission_module="fees"))

reg(ResourceConfig(
    "expenses", Expense, "Expenses", group="Finance", icon="bi-cash-stack",
    columns=[col("Category", "category"), col("Description", "description"), col("Amount", "amount"),
             col("Date", "expense_date")],
    form_fields=[ff("category", "Category"), ff("description", "Description"),
                 ff("amount", "Amount", "number"), ff("vendor_id", "Vendor", "select", False, opts(Vendor)),
                 ff("department_id", "Department", "select", False, opts(Department)),
                 ff("expense_date", "Date", "date"), ff("voucher_number", "Voucher")],
    permission_module="finance"))

reg(ResourceConfig(
    "budgets", Budget, "Budgets", group="Finance", icon="bi-pie-chart",
    columns=[col("Name", "name"), col("Department", "department.name"), col("FY", "financial_year"),
             col("Allocated", "allocated_amount"), col("Spent", "spent_amount")],
    form_fields=[ff("name", "Name"), ff("department_id", "Department", "select", False, opts(Department)),
                 ff("financial_year", "Financial year"), ff("allocated_amount", "Allocated", "number"),
                 ff("spent_amount", "Spent", "number")],
    permission_module="finance"))

reg(ResourceConfig(
    "ledger-entries", LedgerEntry, "Ledger", group="Finance", icon="bi-journal-text",
    columns=[col("Date", "entry_date"), col("Account", "account"), col("Description", "description"),
             col("Debit", "debit"), col("Credit", "credit")],
    form_fields=[ff("entry_date", "Date", "date"), ff("account", "Account"),
                 ff("description", "Description"), ff("debit", "Debit", "number"),
                 ff("credit", "Credit", "number"), ff("reference", "Reference"),
                 ff("financial_year", "Financial year")],
    permission_module="finance"))


# ===========================================================================
# Infrastructure, inventory, network, digital identity
# ===========================================================================
reg(ResourceConfig(
    "laboratories", Laboratory, "Laboratories", group="Infrastructure", icon="bi-cpu",
    columns=[col("Code", "code"), col("Name", "name"), col("Type", "lab_type"),
             col("Capacity", "capacity"), col("In-charge", "in_charge.full_name")],
    form_fields=[ff("name", "Name", required=True), ff("code", "Code"), ff("lab_type", "Type"),
                 ff("department_id", "Department", "select", False, opts(Department)),
                 ff("building_id", "Building", "select", False, opts(Building)),
                 ff("room_id", "Room", "select", False, opts(Room, "room_number")),
                 ff("floor", "Floor", "number"), ff("capacity", "Capacity", "number"),
                 ff("in_charge_id", "In-charge", "select", False, employee_opts),
                 ff("assistant_id", "Assistant", "select", False, employee_opts),
                 ff("operating_hours", "Operating hours"), ff("network_config", "Network config", "textarea"),
                 ff("safety_info", "Safety info", "textarea")],
    search_fields=["name", "code"], permission_module="infrastructure"))

reg(ResourceConfig(
    "laboratory-equipment", LaboratoryEquipment, "Lab equipment", group="Infrastructure", icon="bi-tools",
    columns=[col("Asset no", "asset_number"), col("Name", "name"), col("Lab", "laboratory.name"),
             col("Condition", "condition"), col("Cost", "cost")],
    form_fields=[ff("laboratory_id", "Laboratory", "select", False, opts(Laboratory)),
                 ff("asset_number", "Asset number"), ff("serial_number", "Serial number"),
                 ff("name", "Name", required=True), ff("category", "Category"),
                 ff("manufacturer", "Manufacturer"), ff("model", "Model"),
                 ff("purchase_date", "Purchase date", "date"), ff("warranty_until", "Warranty until", "date"),
                 ff("vendor_id", "Vendor", "select", False, opts(Vendor)), ff("cost", "Cost", "number"),
                 ff("condition", "Condition"), ff("amc_details", "AMC details"),
                 ff("last_calibration", "Last calibration", "date")],
    permission_module="infrastructure"))

reg(ResourceConfig(
    "assets", Asset, "Assets", group="Infrastructure", icon="bi-box",
    columns=[col("Tag", "asset_tag"), col("Name", "name"), col("Category", "category"),
             col("Location", "location"), col("Condition", "condition")],
    form_fields=[ff("asset_tag", "Asset tag"), ff("name", "Name", required=True), ff("category", "Category"),
                 ff("location", "Location"), ff("department_id", "Department", "select", False, opts(Department)),
                 ff("building_id", "Building", "select", False, opts(Building)),
                 ff("room_id", "Room", "select", False, opts(Room, "room_number")),
                 ff("purchase_date", "Purchase date", "date"), ff("purchase_cost", "Purchase cost", "number"),
                 ff("current_value", "Current value", "number"), ff("depreciation_rate", "Depreciation %", "number"),
                 ff("warranty_until", "Warranty until", "date"), ff("amc_until", "AMC until", "date"),
                 ff("condition", "Condition"), ff("status", "Status")],
    search_fields=["name", "asset_tag"], permission_module="infrastructure"))

reg(ResourceConfig(
    "asset-assignments", AssetAssignment, "Asset assignments", group="Infrastructure", icon="bi-person-check",
    columns=[col("Asset", "asset.name"), col("Employee", "employee.full_name"), col("Assigned", "assigned_on"),
             col("Returned", "returned_on")],
    form_fields=[ff("asset_id", "Asset", "select", True, opts(Asset)),
                 ff("employee_id", "Employee", "select", False, employee_opts),
                 ff("student_id", "Student", "select", False, student_opts),
                 ff("assigned_on", "Assigned on", "date"), ff("returned_on", "Returned on", "date"),
                 ff("remarks", "Remarks")],
    permission_module="infrastructure"))

reg(ResourceConfig(
    "maintenance-tickets", MaintenanceTicket, "Maintenance", group="Infrastructure", icon="bi-wrench-adjustable",
    columns=[col("Ticket", "ticket_number"), col("Title", "title"), col("Category", "category"),
             col("Priority", "priority"), col("Status", "status")],
    form_fields=[ff("ticket_number", "Ticket number"), ff("title", "Title", required=True),
                 ff("category", "Category"), ff("description", "Description", "textarea"),
                 ff("location", "Location"), ff("building_id", "Building", "select", False, opts(Building)),
                 ff("room_id", "Room", "select", False, opts(Room, "room_number")),
                 ff("assigned_to_id", "Assigned to", "select", False, employee_opts),
                 ff("priority", "Priority"), ff("status", "Status"), ff("sla_hours", "SLA hours", "number"),
                 ff("cost_estimate", "Cost estimate", "number")],
    search_fields=["title", "ticket_number"], permission_module="infrastructure"))

reg(ResourceConfig(
    "maintenance-logs", MaintenanceLog, "Maintenance logs", group="Infrastructure", icon="bi-journal-text",
    columns=[col("Ticket", "ticket.ticket_number"), col("Note", "note"), col("Status", "status"),
             col("Cost", "cost")],
    form_fields=[ff("ticket_id", "Ticket", "select", True, opts(MaintenanceTicket, "ticket_number")),
                 ff("note", "Note", "textarea"), ff("status", "Status"), ff("cost", "Cost", "number")],
    permission_module="infrastructure"))

reg(ResourceConfig(
    "utility-records", UtilityRecord, "Utilities", group="Infrastructure", icon="bi-lightning-charge",
    columns=[col("Type", "utility_type"), col("Building", "building.name"), col("Date", "reading_date"),
             col("Consumption", "consumption"), col("Cost", "cost")],
    form_fields=[ff("utility_type", "Type"), ff("building_id", "Building", "select", False, opts(Building)),
                 ff("reading_date", "Date", "date"), ff("consumption", "Consumption", "number"),
                 ff("unit", "Unit"), ff("cost", "Cost", "number")],
    permission_module="infrastructure"))

reg(ResourceConfig(
    "vendors", Vendor, "Vendors", group="Inventory", icon="bi-truck",
    columns=[col("Code", "code"), col("Name", "name"), col("Category", "category"),
             col("Contact", "contact_person"), col("Rating", "rating")],
    form_fields=[ff("name", "Name", required=True), ff("code", "Code"), ff("contact_person", "Contact person"),
                 ff("phone", "Phone"), ff("email", "Email", "email"), ff("address", "Address"),
                 ff("gst_number", "GST number"), ff("category", "Category"), ff("rating", "Rating", "number"),
                 ff("is_active", "Active", "checkbox")],
    search_fields=["name", "code"], permission_module="inventory"))

reg(ResourceConfig(
    "inventory-items", InventoryItem, "Inventory items", group="Inventory", icon="bi-boxes",
    columns=[col("Code", "item_code"), col("Name", "name"), col("Category", "category"),
             col("Qty", "quantity"), col("Reorder", "reorder_level"), col("Unit price", "unit_price")],
    form_fields=[ff("item_code", "Item code"), ff("name", "Name", required=True), ff("category", "Category"),
                 ff("unit", "Unit"), ff("quantity", "Quantity", "number"),
                 ff("reorder_level", "Reorder level", "number"), ff("unit_price", "Unit price", "number"),
                 ff("location", "Location"), ff("department_id", "Department", "select", False, opts(Department))],
    search_fields=["name", "item_code"], permission_module="inventory"))

reg(ResourceConfig(
    "purchase-orders", PurchaseOrder, "Purchase orders", group="Inventory", icon="bi-cart-check",
    columns=[col("PO", "po_number"), col("Vendor", "vendor.name"), col("Total", "total_amount"),
             col("Status", "status")],
    form_fields=[ff("po_number", "PO number"), ff("vendor_id", "Vendor", "select", False, opts(Vendor)),
                 ff("department_id", "Department", "select", False, opts(Department)),
                 ff("requisition_note", "Requisition note", "textarea"),
                 ff("total_amount", "Total amount", "number"), ff("order_date", "Order date", "date"),
                 ff("expected_date", "Expected date", "date"), ff("status", "Status"),
                 ff("received_date", "Received date", "date"), ff("inspection_status", "Inspection")],
    search_fields=["po_number"], permission_module="inventory"))

reg(ResourceConfig(
    "purchase-order-items", PurchaseOrderItem, "PO items", group="Inventory", icon="bi-list-ul",
    columns=[col("PO", "purchase_order.po_number"), col("Description", "description"),
             col("Qty", "quantity"), col("Unit price", "unit_price"), col("Total", "total")],
    form_fields=[ff("purchase_order_id", "Purchase order", "select", True, opts(PurchaseOrder, "po_number")),
                 ff("item_id", "Item", "select", False, opts(InventoryItem)),
                 ff("description", "Description"), ff("quantity", "Quantity", "number"),
                 ff("unit_price", "Unit price", "number"), ff("total", "Total", "number")],
    permission_module="inventory"))

reg(ResourceConfig(
    "stock-transactions", StockTransaction, "Stock", group="Inventory", icon="bi-arrow-left-right",
    columns=[col("Item", "item_id"), col("Type", "transaction_type"), col("Qty", "quantity"),
             col("Date", "transaction_date")],
    form_fields=[ff("item_id", "Item", "select", True, opts(InventoryItem)),
                 ff("transaction_type", "Type"), ff("quantity", "Quantity", "number"),
                 ff("reference", "Reference"), ff("department_id", "Department", "select", False, opts(Department)),
                 ff("note", "Note"), ff("transaction_date", "Date", "date")],
    permission_module="inventory"))

reg(ResourceConfig(
    "network-devices", NetworkDevice, "Network devices", group="Network", icon="bi-router",
    columns=[col("Name", "name"), col("Type", "device_type"), col("Vendor", "vendor"),
             col("Management IP", "management_ip"), col("Status", "status")],
    form_fields=[ff("name", "Name", required=True), ff("device_type", "Type"), ff("vendor", "Vendor"),
                 ff("model", "Model"), ff("serial_number", "Serial number"),
                 ff("management_ip", "Management IP"), ff("mac_address", "MAC address"),
                 ff("building_id", "Building", "select", False, opts(Building)),
                 ff("location", "Location"), ff("rack_number", "Rack"),
                 ff("firmware", "Firmware"), ff("software_version", "Software version"),
                 ff("warranty_until", "Warranty until", "date"), ff("status", "Status")],
    search_fields=["name", "management_ip", "vendor"], permission_module="network"))

reg(ResourceConfig(
    "network-interfaces", NetworkInterface, "Interfaces", group="Network", icon="bi-ethernet",
    columns=[col("Device", "device.name"), col("Name", "name"), col("Type", "interface_type"),
             col("Speed", "speed_mbps"), col("Status", "status")],
    form_fields=[ff("device_id", "Device", "select", True, opts(NetworkDevice)),
                 ff("name", "Name"), ff("interface_type", "Type"), ff("speed_mbps", "Speed (Mbps)", "number"),
                 ff("vlan_id", "VLAN", "select", False, opts(VLAN, "name")),
                 ff("ip_address", "IP address"), ff("status", "Status"), ff("utilization", "Utilization %", "number")],
    permission_module="network"))

reg(ResourceConfig(
    "network-links", NetworkLink, "Links", group="Network", icon="bi-diagram-2",
    columns=[col("Source", "source_device.name"), col("Target", "target_device.name"),
             col("Medium", "medium"), col("Status", "status")],
    form_fields=[ff("source_device_id", "Source", "select", True, opts(NetworkDevice)),
                 ff("target_device_id", "Target", "select", True, opts(NetworkDevice)),
                 ff("link_type", "Link type"), ff("medium", "Medium"),
                 ff("bandwidth_mbps", "Bandwidth (Mbps)", "number"), ff("status", "Status")],
    permission_module="network"))

reg(ResourceConfig(
    "vlans", VLAN, "VLANs", group="Network", icon="bi-diagram-3",
    columns=[col("VLAN ID", "vlan_id"), col("Name", "name"), col("Purpose", "purpose"),
             col("Subnet", "subnet"), col("Gateway", "gateway")],
    form_fields=[ff("vlan_id", "VLAN ID", "number", True), ff("name", "Name", required=True),
                 ff("purpose", "Purpose"), ff("subnet", "Subnet"), ff("gateway", "Gateway"),
                 ff("dhcp_scope", "DHCP scope")],
    permission_module="network"))

reg(ResourceConfig(
    "subnets", Subnet, "Subnets", group="Network", icon="bi-hdd-network",
    columns=[col("Network", "network"), col("Mask", "mask"), col("Gateway", "gateway"),
             col("Purpose", "purpose")],
    form_fields=[ff("network", "Network"), ff("mask", "Mask"), ff("gateway", "Gateway"),
                 ff("vlan_id", "VLAN", "select", False, opts(VLAN, "name")), ff("purpose", "Purpose")],
    permission_module="network"))

reg(ResourceConfig(
    "access-points", AccessPoint, "Access points", group="Network", icon="bi-wifi",
    columns=[col("Name", "name"), col("Location", "location"), col("SSID", "ssid.name"),
             col("Clients", "connected_clients"), col("Health", "health")],
    form_fields=[ff("name", "Name"), ff("device_id", "Device", "select", False, opts(NetworkDevice)),
                 ff("building_id", "Building", "select", False, opts(Building)), ff("floor", "Floor", "number"),
                 ff("location", "Location"), ff("mac_address", "MAC"), ff("ssid_id", "SSID", "select", False, opts(WirelessSSID)),
                 ff("connected_clients", "Clients", "number"), ff("health", "Health")],
    permission_module="network"))

reg(ResourceConfig(
    "wireless-ssids", WirelessSSID, "SSIDs", group="Network", icon="bi-broadcast",
    columns=[col("Name", "name"), col("Audience", "audience"), col("Security", "security"),
             col("Active", "is_active")],
    form_fields=[ff("name", "Name", required=True), ff("audience", "Audience"),
                 ff("security", "Security"), ff("vlan_id", "VLAN", "select", False, opts(VLAN, "name")),
                 ff("is_active", "Active", "checkbox"),
                 ff("bandwidth_policy_id", "Bandwidth policy", "select", False, opts(BandwidthPolicy))],
    permission_module="network"))

reg(ResourceConfig(
    "bandwidth-policies", BandwidthPolicy, "Bandwidth policies", group="Network", icon="bi-speedometer2",
    columns=[col("Name", "name"), col("Down Kbps", "download_kbps"), col("Up Kbps", "upload_kbps"),
             col("Device limit", "device_limit")],
    form_fields=[ff("name", "Name"), ff("download_kbps", "Download (kbps)", "number"),
                 ff("upload_kbps", "Upload (kbps)", "number"), ff("device_limit", "Device limit", "number"),
                 ff("access_schedule", "Access schedule")],
    permission_module="network"))

reg(ResourceConfig(
    "network-users", NetworkUser, "Network users", group="Network", icon="bi-person-badge",
    columns=[col("Username", "username"), col("Type", "account_type"), col("Auth", "auth_method"),
             col("Active", "is_active")],
    form_fields=[ff("user_id", "User", "select", False, user_opts), ff("username", "Username"),
                 ff("account_type", "Account type"), ff("auth_method", "Auth method"),
                 ff("mac_address", "MAC"), ff("is_active", "Active", "checkbox")],
    permission_module="network"))

reg(ResourceConfig(
    "network-alerts", NetworkAlert, "Network alerts", group="Network", icon="bi-exclamation-triangle",
    columns=[col("Device", "device.name"), col("Severity", "severity"), col("Message", "message"),
             col("Resolved", "is_resolved")],
    form_fields=[ff("device_id", "Device", "select", False, opts(NetworkDevice)),
                 ff("severity", "Severity"), ff("message", "Message"), ff("metric", "Metric"),
                 ff("value", "Value"), ff("is_resolved", "Resolved", "checkbox")],
    permission_module="network"))

reg(ResourceConfig(
    "configuration-backups", ConfigurationBackup, "Config backups", group="Network", icon="bi-save",
    columns=[col("Device", "device.name"), col("Version", "version"), col("Taken", "taken_at"),
             col("Note", "change_note")],
    form_fields=[ff("device_id", "Device", "select", True, opts(NetworkDevice)),
                 ff("backup_file", "Backup file"), ff("version", "Version"), ff("checksum", "Checksum"),
                 ff("taken_at", "Taken at", "datetime-local"), ff("change_note", "Change note", "textarea")],
    permission_module="network"))

reg(ResourceConfig(
    "email-accounts", EmailAccount, "Email accounts", group="Digital identity", icon="bi-envelope-at",
    columns=[col("Email", "email_address"), col("Type", "account_type"), col("Provider", "provider"),
             col("Active", "is_active")],
    form_fields=[ff("user_id", "User", "select", False, user_opts), ff("email_address", "Email address", "email", True),
                 ff("account_type", "Type"), ff("provider", "Provider"),
                 ff("mailbox_quota_mb", "Quota (MB)", "number"), ff("used_mb", "Used (MB)", "number"),
                 ff("is_active", "Active", "checkbox"), ff("provisioned_on", "Provisioned on", "date")],
    search_fields=["email_address"], permission_module="digital_identity"))

reg(ResourceConfig(
    "institutional-accounts", InstitutionalAccount, "Institutional accounts", group="Digital identity",
    icon="bi-person-vcard",
    columns=[col("User", "user.username"), col("System", "system"), col("Active", "is_active"),
             col("Sync", "sync_status")],
    form_fields=[ff("user_id", "User", "select", True, user_opts), ff("system", "System"),
                 ff("username", "Username"), ff("is_active", "Active", "checkbox"),
                 ff("provisioned_on", "Provisioned on", "date"), ff("sync_status", "Sync status")],
    permission_module="digital_identity"))

reg(ResourceConfig(
    "identity-providers", IdentityProvider, "Identity providers", group="Digital identity", icon="bi-shield-lock",
    columns=[col("Name", "name"), col("Type", "provider_type"), col("Host", "host"),
             col("Enabled", "is_enabled"), col("Status", "connection_status")],
    form_fields=[ff("name", "Name", required=True), ff("provider_type", "Type"), ff("host", "Host"),
                 ff("port", "Port", "number"), ff("base_dn", "Base DN"), ff("client_id", "Client ID"),
                 ff("is_enabled", "Enabled", "checkbox")],
    permission_module="digital_identity"))

reg(ResourceConfig(
    "directory-sync-logs", DirectorySyncLog, "Directory sync", group="Digital identity", icon="bi-arrow-repeat",
    columns=[col("Provider", "provider.name"), col("Status", "status"), col("Created", "created_count"),
             col("Failed", "failed_count")],
    form_fields=[ff("provider_id", "Provider", "select", True, opts(IdentityProvider)),
                 ff("started_at", "Started at", "datetime-local"), ff("finished_at", "Finished at", "datetime-local"),
                 ff("created_count", "Created", "number"), ff("updated_count", "Updated", "number"),
                 ff("failed_count", "Failed", "number"), ff("status", "Status"), ff("message", "Message", "textarea")],
    permission_module="digital_identity"))

reg(ResourceConfig(
    "software-licenses", SoftwareLicense, "Software licenses", group="Digital identity", icon="bi-key",
    columns=[col("Name", "name"), col("Vendor", "vendor"), col("Seats", "total_seats"),
             col("Used", "used_seats"), col("Expiry", "expiry_date")],
    form_fields=[ff("name", "Name", required=True), ff("vendor", "Vendor"), ff("license_type", "Type"),
                 ff("total_seats", "Total seats", "number"), ff("used_seats", "Used seats", "number"),
                 ff("expiry_date", "Expiry date", "date"), ff("cost", "Cost", "number")],
    permission_module="digital_identity"))

reg(ResourceConfig(
    "student-devices", StudentDeviceRecord, "Lab devices", group="Digital identity", icon="bi-pc-display",
    columns=[col("Hostname", "hostname"), col("IP", "ip_address"), col("OS", "operating_system"),
             col("Status", "asset_status")],
    form_fields=[ff("student_id", "Student", "select", False, student_opts),
                 ff("device_name", "Device name"), ff("hostname", "Hostname"), ff("ip_address", "IP address"),
                 ff("mac_address", "MAC"), ff("operating_system", "Operating system"),
                 ff("installed_apps", "Installed apps", "textarea"), ff("ram_gb", "RAM (GB)", "number"),
                 ff("cpu", "CPU"), ff("storage_gb", "Storage (GB)", "number"),
                 ff("laboratory_id", "Laboratory", "select", False, opts(Laboratory)),
                 ff("asset_status", "Status")],
    permission_module="digital_identity"))


# ===========================================================================
# Library
# ===========================================================================
reg(ResourceConfig(
    "library-books", LibraryBook, "Books", group="Library", icon="bi-book-half",
    columns=[col("ISBN", "isbn"), col("Title", "title"), col("Author", "author"),
             col("Type", "book_type"), col("Available", "available_copies")],
    form_fields=[ff("isbn", "ISBN"), ff("title", "Title", required=True), ff("author", "Author"),
                 ff("publisher", "Publisher"), ff("edition", "Edition"),
                 ff("subject_classification", "Classification"),
                 ff("department_id", "Department", "select", False, opts(Department)),
                 ff("book_type", "Type"), ff("total_copies", "Total copies", "number"),
                 ff("available_copies", "Available copies", "number"), ff("rack_number", "Rack"),
                 ff("price", "Price", "number")],
    search_fields=["title", "author", "isbn"], permission_module="library"))

reg(ResourceConfig(
    "library-copies", LibraryCopy, "Copies", group="Library", icon="bi-collection",
    columns=[col("Accession", "accession_number"), col("Book", "book.title"), col("Barcode", "barcode"),
             col("Available", "is_available")],
    form_fields=[ff("book_id", "Book", "select", True, opts(LibraryBook, "title")),
                 ff("accession_number", "Accession number"), ff("barcode", "Barcode"),
                 ff("rfid_tag", "RFID tag"), ff("condition", "Condition"),
                 ff("is_available", "Available", "checkbox")],
    permission_module="library"))

reg(ResourceConfig(
    "library-transactions", LibraryTransaction, "Circulation", group="Library", icon="bi-arrow-left-right",
    columns=[col("Book", "book.title"), col("Student", "student.full_name"), col("Issued", "issue_date"),
             col("Due", "due_date"), col("Status", "status"), col("Fine", "fine_amount")],
    form_fields=[ff("copy_id", "Copy", "select", False, opts(LibraryCopy, "accession_number")),
                 ff("book_id", "Book", "select", False, opts(LibraryBook, "title")),
                 ff("member_type", "Member type"), ff("student_id", "Student", "select", False, student_opts),
                 ff("employee_id", "Employee", "select", False, employee_opts),
                 ff("issue_date", "Issue date", "date"), ff("due_date", "Due date", "date"),
                 ff("return_date", "Return date", "date"), ff("fine_amount", "Fine", "number"),
                 ff("status", "Status")],
    permission_module="library"))

reg(ResourceConfig(
    "library-members", LibraryMember, "Library members", group="Library", icon="bi-person-vcard",
    columns=[col("Member code", "member_code"), col("Type", "member_type"), col("Max books", "max_books"),
             col("Active", "is_active")],
    form_fields=[ff("user_id", "User", "select", False, user_opts), ff("member_code", "Member code"),
                 ff("member_type", "Member type"), ff("max_books", "Max books", "number"),
                 ff("is_active", "Active", "checkbox")],
    permission_module="library"))


# ===========================================================================
# Hostel & transport
# ===========================================================================
reg(ResourceConfig(
    "hostel-blocks", HostelBlock, "Hostel blocks", group="Hostel", icon="bi-house-door",
    columns=[col("Name", "name"), col("Gender", "gender"), col("Capacity", "capacity"),
             col("Occupied", "occupied"), col("Warden", "warden.full_name")],
    form_fields=[ff("name", "Name", required=True), ff("gender", "Gender"),
                 ff("building_id", "Building", "select", False, opts(Building)),
                 ff("floors", "Floors", "number"), ff("warden_id", "Warden", "select", False, employee_opts),
                 ff("capacity", "Capacity", "number"), ff("occupied", "Occupied", "number")],
    permission_module="hostel"))

reg(ResourceConfig(
    "hostel-rooms", HostelRoom, "Hostel rooms", group="Hostel", icon="bi-door-closed",
    columns=[col("Block", "block.name"), col("Room", "room_number"), col("Capacity", "capacity"),
             col("Occupied", "occupied_beds"), col("Rent", "monthly_rent")],
    form_fields=[ff("block_id", "Block", "select", False, opts(HostelBlock)),
                 ff("room_number", "Room number", required=True), ff("floor", "Floor", "number"),
                 ff("capacity", "Capacity", "number"), ff("occupied_beds", "Occupied beds", "number"),
                 ff("room_type", "Room type"), ff("monthly_rent", "Monthly rent", "number")],
    permission_module="hostel"))

reg(ResourceConfig(
    "hostel-allocations", HostelAllocation, "Allocations", group="Hostel", icon="bi-person-workspace",
    columns=[col("Student", "student.full_name"), col("Room", "room.room_number"), col("Bed", "bed_number"),
             col("Status", "status")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("room_id", "Room", "select", True, opts(HostelRoom, "room_number")),
                 ff("bed_number", "Bed number"), ff("check_in_date", "Check-in", "date"),
                 ff("check_out_date", "Check-out", "date"), ff("status", "Status")],
    permission_module="hostel"))

reg(ResourceConfig(
    "hostel-leaves", HostelLeave, "Hostel leave", group="Hostel", icon="bi-calendar-x",
    columns=[col("Student", "student.full_name"), col("From", "from_date"), col("To", "to_date"),
             col("Destination", "destination"), col("Status", "status")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("from_date", "From", "date"), ff("to_date", "To", "date"),
                 ff("reason", "Reason", "textarea"), ff("destination", "Destination"), ff("status", "Status")],
    permission_module="hostel"))

reg(ResourceConfig(
    "mess-records", MessRecord, "Mess", group="Hostel", icon="bi-egg-fried",
    columns=[col("Block", "block_id"), col("Date", "record_date"), col("Meal", "meal"),
             col("Attendance", "attendance_count"), col("Cost", "cost")],
    form_fields=[ff("block_id", "Block", "select", False, opts(HostelBlock)),
                 ff("record_date", "Date", "date"), ff("meal", "Meal"), ff("menu", "Menu", "textarea"),
                 ff("attendance_count", "Attendance", "number"), ff("cost", "Cost", "number")],
    permission_module="hostel"))

reg(ResourceConfig(
    "hostel-visitors", HostelVisitor, "Hostel visitors", group="Hostel", icon="bi-person-arms-up",
    columns=[col("Student", "student.full_name"), col("Visitor", "visitor_name"), col("Relation", "relation"),
             col("In", "in_time"), col("Out", "out_time")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("visitor_name", "Visitor name"), ff("relation", "Relation"), ff("phone", "Phone"),
                 ff("purpose", "Purpose"), ff("in_time", "In time", "datetime-local"),
                 ff("out_time", "Out time", "datetime-local")],
    permission_module="hostel"))

reg(ResourceConfig(
    "transport-vehicles", TransportVehicle, "Vehicles", group="Transport", icon="bi-bus-front",
    columns=[col("Reg no", "registration_number"), col("Type", "vehicle_type"), col("Capacity", "capacity"),
             col("Driver", "driver_name"), col("Status", "status")],
    form_fields=[ff("registration_number", "Registration number", required=True), ff("vehicle_type", "Type"),
                 ff("model", "Model"), ff("capacity", "Capacity", "number"),
                 ff("insurance_expiry", "Insurance expiry", "date"), ff("fitness_expiry", "Fitness expiry", "date"),
                 ff("permit_expiry", "Permit expiry", "date"), ff("driver_name", "Driver name"),
                 ff("driver_phone", "Driver phone"), ff("driver_license", "Driver license"),
                 ff("conductor_name", "Conductor"), ff("gps_device_id", "GPS device ID"),
                 ff("last_service_date", "Last service", "date"), ff("status", "Status")],
    search_fields=["registration_number", "driver_name"], permission_module="transport"))

reg(ResourceConfig(
    "transport-routes", TransportRoute, "Routes", group="Transport", icon="bi-signpost-2",
    columns=[col("Name", "name"), col("Code", "code"), col("Start", "start_point"), col("End", "end_point"),
             col("Distance", "distance_km"), col("Fare", "fare")],
    form_fields=[ff("name", "Name", required=True), ff("code", "Code"), ff("start_point", "Start point"),
                 ff("end_point", "End point"), ff("distance_km", "Distance (km)", "number"),
                 ff("vehicle_id", "Vehicle", "select", False, opts(TransportVehicle, "registration_number")),
                 ff("fare", "Fare", "number"), ff("morning_time", "Morning time"),
                 ff("evening_time", "Evening time")],
    search_fields=["name", "code"], permission_module="transport"))

reg(ResourceConfig(
    "transport-stops", TransportStop, "Stops", group="Transport", icon="bi-geo-alt",
    columns=[col("Route", "route.name"), col("Stop", "name"), col("Seq", "sequence"),
             col("Arrival", "arrival_time")],
    form_fields=[ff("route_id", "Route", "select", True, opts(TransportRoute)),
                 ff("name", "Name", required=True), ff("sequence", "Sequence", "number"),
                 ff("arrival_time", "Arrival time"), ff("latitude", "Latitude", "number"),
                 ff("longitude", "Longitude", "number")],
    permission_module="transport"))

reg(ResourceConfig(
    "transport-allocations", TransportAllocation, "Transport allocation", group="Transport", icon="bi-person-badge",
    columns=[col("Student", "student.full_name"), col("Route", "route.name"), col("Pass", "pass_number"),
             col("Status", "status")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts),
                 ff("route_id", "Route", "select", True, opts(TransportRoute)),
                 ff("stop_id", "Stop", "select", False, opts(TransportStop)),
                 ff("pass_number", "Pass number"), ff("valid_from", "Valid from", "date"),
                 ff("valid_to", "Valid to", "date"), ff("fare_paid", "Fare paid", "number"),
                 ff("status", "Status")],
    permission_module="transport"))

reg(ResourceConfig(
    "vehicle-trips", VehicleTrip, "Trips", group="Transport", icon="bi-signpost-split",
    columns=[col("Vehicle", "vehicle.registration_number"), col("Route", "route.name"), col("Date", "trip_date"),
             col("Direction", "direction"), col("Status", "status")],
    form_fields=[ff("vehicle_id", "Vehicle", "select", False, opts(TransportVehicle, "registration_number")),
                 ff("route_id", "Route", "select", False, opts(TransportRoute)),
                 ff("trip_date", "Date", "date"), ff("direction", "Direction"),
                 ff("start_time", "Start", "datetime-local"), ff("end_time", "End", "datetime-local"),
                 ff("students_count", "Students", "number"), ff("fuel_used_liters", "Fuel (L)", "number"),
                 ff("status", "Status")],
    permission_module="transport"))

reg(ResourceConfig(
    "vehicle-maintenance", VehicleMaintenance, "Vehicle maintenance", group="Transport", icon="bi-tools",
    columns=[col("Vehicle", "vehicle.registration_number"), col("Type", "maintenance_type"),
             col("Cost", "cost"), col("Date", "service_date"), col("Next", "next_service_date")],
    form_fields=[ff("vehicle_id", "Vehicle", "select", False, opts(TransportVehicle, "registration_number")),
                 ff("maintenance_type", "Type"), ff("description", "Description"),
                 ff("cost", "Cost", "number"), ff("service_date", "Service date", "date"),
                 ff("next_service_date", "Next service", "date")],
    permission_module="transport"))


# ===========================================================================
# Placement, research, accreditation, LMS, security, helpdesk, notifications
# ===========================================================================
reg(ResourceConfig(
    "companies", Company, "Companies", group="Placement", icon="bi-briefcase",
    columns=[col("Name", "name"), col("Industry", "industry"), col("Tier", "tier"),
             col("Contact", "contact_person")],
    form_fields=[ff("name", "Name", required=True), ff("industry", "Industry"), ff("website", "Website"),
                 ff("contact_person", "Contact person"), ff("contact_email", "Contact email", "email"),
                 ff("contact_phone", "Contact phone"), ff("address", "Address"), ff("tier", "Tier"),
                 ff("is_active", "Active", "checkbox")],
    search_fields=["name", "industry"], permission_module="placement"))

reg(ResourceConfig(
    "placement-drives", PlacementDrive, "Placement drives", group="Placement", icon="bi-megaphone",
    columns=[col("Title", "title"), col("Company", "company.name"), col("Role", "job_role"),
             col("Package", "package_lpa"), col("Status", "status")],
    form_fields=[ff("company_id", "Company", "select", True, opts(Company)),
                 ff("title", "Title"), ff("job_role", "Job role"), ff("job_description", "Description", "textarea"),
                 ff("package_lpa", "Package (LPA)", "number"), ff("eligibility_cgpa", "Eligibility CGPA", "number"),
                 ff("eligible_departments", "Eligible departments"), ff("drive_date", "Drive date", "date"),
                 ff("registration_deadline", "Registration deadline", "date"), ff("location", "Location"),
                 ff("status", "Status")],
    search_fields=["title", "job_role"], permission_module="placement"))

reg(ResourceConfig(
    "placement-applications", PlacementApplication, "Applications", group="Placement", icon="bi-file-person",
    columns=[col("Drive", "drive.title"), col("Student", "student.full_name"), col("Status", "status"),
             col("Package", "offer_package_lpa")],
    form_fields=[ff("drive_id", "Drive", "select", True, opts(PlacementDrive, "title")),
                 ff("student_id", "Student", "select", True, student_opts),
                 ff("resume_path", "Resume"), ff("applied_on", "Applied on", "date"),
                 ff("current_round", "Current round"), ff("status", "Status"),
                 ff("offer_package_lpa", "Offer package (LPA)", "number")],
    permission_module="placement"))

reg(ResourceConfig(
    "student-skills", StudentSkill, "Skills", group="Placement", icon="bi-lightbulb",
    columns=[col("Student", "student.full_name"), col("Skill", "skill"), col("Proficiency", "proficiency"),
             col("Certified", "certified")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts), ff("skill", "Skill"),
                 ff("proficiency", "Proficiency"), ff("certified", "Certified", "checkbox")],
    permission_module="placement"))

reg(ResourceConfig(
    "internships", Internship, "Internships", group="Placement", icon="bi-briefcase-fill",
    columns=[col("Student", "student.full_name"), col("Company", "company_name"), col("Role", "role"),
             col("Status", "status")],
    form_fields=[ff("student_id", "Student", "select", True, student_opts), ff("company_name", "Company"),
                 ff("role", "Role"), ff("from_date", "From", "date"), ff("to_date", "To", "date"),
                 ff("stipend", "Stipend", "number"), ff("status", "Status")],
    permission_module="placement"))

reg(ResourceConfig(
    "research-projects", ResearchProject, "Research projects", group="Research", icon="bi-flask",
    columns=[col("Title", "title"), col("PI", "principal_investigator.full_name"), col("Agency", "funding_agency"),
             col("Grant", "grant_amount"), col("Status", "status")],
    form_fields=[ff("title", "Title", required=True),
                 ff("principal_investigator_id", "Principal investigator", "select", False, employee_opts),
                 ff("department_id", "Department", "select", False, opts(Department)),
                 ff("funding_agency", "Funding agency"), ff("grant_amount", "Grant amount", "number"),
                 ff("sanctioned_date", "Sanctioned date", "date"), ff("start_date", "Start date", "date"),
                 ff("end_date", "End date", "date"), ff("status", "Status"),
                 ff("progress_percent", "Progress %", "number"), ff("expenditure", "Expenditure", "number"),
                 ff("ethics_approval", "Ethics approval", "checkbox")],
    search_fields=["title", "funding_agency"], permission_module="research"))

reg(ResourceConfig(
    "research-proposals", ResearchProposal, "Proposals", group="Research", icon="bi-file-earmark-richtext",
    columns=[col("Title", "title"), col("Agency", "funding_agency"), col("Amount", "requested_amount"),
             col("Status", "status")],
    form_fields=[ff("title", "Title", required=True),
                 ff("submitted_by_id", "Submitted by", "select", False, employee_opts),
                 ff("funding_agency", "Funding agency"), ff("requested_amount", "Requested amount", "number"),
                 ff("submitted_date", "Submitted date", "date"), ff("status", "Status")],
    permission_module="research"))

reg(ResourceConfig(
    "publications", Publication, "Publications", group="Research", icon="bi-journal-richtext",
    columns=[col("Title", "title"), col("Journal", "journal_name"), col("Type", "publication_type"),
             col("Year", "publication_year"), col("Indexing", "indexing")],
    form_fields=[ff("title", "Title", required=True), ff("author_ids", "Authors"),
                 ff("journal_name", "Journal / conference"), ff("publication_type", "Type"),
                 ff("issn_isbn", "ISSN/ISBN"), ff("volume", "Volume"),
                 ff("publication_year", "Year", "number"), ff("indexing", "Indexing"), ff("doi", "DOI"),
                 ff("department_id", "Department", "select", False, opts(Department))],
    search_fields=["title", "journal_name"], permission_module="research"))

reg(ResourceConfig(
    "patents", Patent, "Patents", group="Research", icon="bi-patch-check",
    columns=[col("Title", "title"), col("Inventors", "inventors"), col("Application", "application_number"),
             col("Status", "status")],
    form_fields=[ff("title", "Title", required=True), ff("inventors", "Inventors"),
                 ff("application_number", "Application number"), ff("filing_date", "Filing date", "date"),
                 ff("grant_date", "Grant date", "date"), ff("status", "Status"),
                 ff("department_id", "Department", "select", False, opts(Department))],
    permission_module="research"))

reg(ResourceConfig(
    "accreditation-bodies", AccreditationBody, "Accreditation bodies", group="Accreditation", icon="bi-award",
    columns=[col("Name", "name"), col("Description", "description")],
    form_fields=[ff("name", "Name", required=True), ff("description", "Description")],
    permission_module="accreditation"))

reg(ResourceConfig(
    "accreditation-records", AccreditationRecord, "Accreditation records", group="Accreditation", icon="bi-clipboard-check",
    columns=[col("Body", "body.name"), col("Criterion", "criterion"), col("Title", "title"),
             col("Status", "status")],
    form_fields=[ff("body_id", "Body", "select", False, opts(AccreditationBody)),
                 ff("criterion", "Criterion"), ff("department_id", "Department", "select", False, opts(Department)),
                 ff("academic_year_id", "Academic year", "select", False, opts(AcademicYear)),
                 ff("title", "Title"), ff("description", "Description", "textarea"),
                 ff("metric_value", "Metric value"), ff("evidence_path", "Evidence"),
                 ff("status", "Status"), ff("version", "Version", "number")],
    search_fields=["criterion", "title"], permission_module="accreditation"))

reg(ResourceConfig(
    "feedback-records", FeedbackRecord, "Feedback", group="Accreditation", icon="bi-chat-square-heart",
    columns=[col("Type", "feedback_type"), col("Subject", "subject.code"), col("Rating", "rating"),
             col("Anonymous", "is_anonymous")],
    form_fields=[ff("feedback_type", "Type"), ff("subject_id", "Subject", "select", False, subject_opts),
                 ff("employee_id", "Employee", "select", False, employee_opts),
                 ff("academic_year_id", "Academic year", "select", False, opts(AcademicYear)),
                 ff("rating", "Rating (1-5)", "number"), ff("comments", "Comments", "textarea"),
                 ff("is_anonymous", "Anonymous", "checkbox")],
    permission_module="accreditation"))

reg(ResourceConfig(
    "course-materials", CourseMaterial, "Course materials", group="LMS", icon="bi-folder2-open",
    columns=[col("Title", "title"), col("Subject", "subject.code"), col("Type", "material_type"),
             col("Unit", "unit_number"), col("Published", "is_published")],
    form_fields=[ff("subject_id", "Subject", "select", True, subject_opts), ff("title", "Title", required=True),
                 ff("material_type", "Type"), ff("description", "Description", "textarea"),
                 ff("file_path", "File path"), ff("external_url", "External URL"),
                 ff("uploaded_by_id", "Uploaded by", "select", False, employee_opts),
                 ff("unit_number", "Unit", "number"), ff("is_published", "Published", "checkbox")],
    search_fields=["title"], permission_module="lms"))

reg(ResourceConfig(
    "online-classes", OnlineClass, "Online classes", group="LMS", icon="bi-camera-video",
    columns=[col("Title", "title"), col("Subject", "subject.code"), col("Scheduled", "scheduled_at"),
             col("Status", "status")],
    form_fields=[ff("subject_id", "Subject", "select", False, subject_opts), ff("title", "Title"),
                 ff("scheduled_at", "Scheduled at", "datetime-local"), ff("duration_minutes", "Duration (min)", "number"),
                 ff("meeting_url", "Meeting URL"), ff("recording_url", "Recording URL"),
                 ff("employee_id", "Faculty", "select", False, employee_opts), ff("status", "Status")],
    permission_module="lms"))

reg(ResourceConfig(
    "quizzes", Quiz, "Quizzes", group="LMS", icon="bi-question-circle",
    columns=[col("Title", "title"), col("Subject", "subject.code"), col("Marks", "total_marks"),
             col("Published", "is_published")],
    form_fields=[ff("subject_id", "Subject", "select", False, subject_opts), ff("title", "Title", required=True),
                 ff("description", "Description", "textarea"), ff("total_marks", "Total marks", "number"),
                 ff("duration_minutes", "Duration (min)", "number"), ff("start_at", "Start at", "datetime-local"),
                 ff("end_at", "End at", "datetime-local"), ff("is_published", "Published", "checkbox")],
    permission_module="lms"))

reg(ResourceConfig(
    "quiz-questions", QuizQuestion, "Quiz questions", group="LMS", icon="bi-patch-question",
    columns=[col("Quiz", "quiz.title"), col("Question", "question_text"), col("Correct", "correct_option"),
             col("Marks", "marks")],
    form_fields=[ff("quiz_id", "Quiz", "select", True, opts(Quiz, "title")),
                 ff("question_text", "Question", "textarea", True), ff("option_a", "Option A"),
                 ff("option_b", "Option B"), ff("option_c", "Option C"), ff("option_d", "Option D"),
                 ff("correct_option", "Correct option"), ff("marks", "Marks", "number")],
    permission_module="lms"))

reg(ResourceConfig(
    "forum-threads", ForumThread, "Discussion threads", group="LMS", icon="bi-chat-dots",
    columns=[col("Title", "title"), col("Subject", "subject.code"), col("Resolved", "is_resolved")],
    form_fields=[ff("subject_id", "Subject", "select", False, subject_opts), ff("title", "Title", required=True),
                 ff("body", "Body", "textarea"), ff("is_resolved", "Resolved", "checkbox")],
    search_fields=["title"], permission_module="lms"))

reg(ResourceConfig(
    "access-cards", AccessCard, "Access cards", group="Security", icon="bi-person-vcard",
    columns=[col("Card", "card_number"), col("Holder", "holder_type"), col("Valid to", "valid_to"),
             col("Active", "is_active"), col("Lost", "is_lost")],
    form_fields=[ff("card_number", "Card number"), ff("holder_type", "Holder type"),
                 ff("student_id", "Student", "select", False, student_opts),
                 ff("employee_id", "Employee", "select", False, employee_opts),
                 ff("rfid_tag", "RFID tag"), ff("issued_on", "Issued on", "date"),
                 ff("valid_to", "Valid to", "date"), ff("is_active", "Active", "checkbox"),
                 ff("is_lost", "Lost", "checkbox")],
    permission_module="security"))

reg(ResourceConfig(
    "visitors", Visitor, "Visitors", group="Security", icon="bi-person-badge",
    columns=[col("Name", "name"), col("Purpose", "purpose"), col("Pass", "pass_number"),
             col("In", "in_time"), col("Status", "status")],
    form_fields=[ff("name", "Name", required=True), ff("phone", "Phone"), ff("id_proof_type", "ID proof type"),
                 ff("id_proof_number", "ID proof number"), ff("purpose", "Purpose"),
                 ff("meeting_person", "Meeting person"),
                 ff("host_department_id", "Department", "select", False, opts(Department)),
                 ff("pass_number", "Pass number"), ff("in_time", "In time", "datetime-local"),
                 ff("out_time", "Out time", "datetime-local"), ff("vehicle_number", "Vehicle number"),
                 ff("status", "Status")],
    search_fields=["name", "pass_number"], permission_module="security"))

reg(ResourceConfig(
    "gate-entries", GateEntry, "Gate entries", group="Security", icon="bi-door-open",
    columns=[col("Person type", "person_type"), col("Gate", "gate"), col("Direction", "direction"),
             col("Time", "entry_time"), col("Method", "method")],
    form_fields=[ff("person_type", "Person type"), ff("student_id", "Student", "select", False, student_opts),
                 ff("employee_id", "Employee", "select", False, employee_opts),
                 ff("visitor_id", "Visitor", "select", False, opts(Visitor)),
                 ff("gate", "Gate"), ff("direction", "Direction"), ff("entry_time", "Time", "datetime-local"),
                 ff("method", "Method"), ff("vehicle_number", "Vehicle number")],
    permission_module="security"))

reg(ResourceConfig(
    "security-incidents", SecurityIncident, "Incidents", group="Security", icon="bi-shield-exclamation",
    columns=[col("Title", "title"), col("Location", "location"), col("Severity", "severity"),
             col("Status", "status")],
    form_fields=[ff("title", "Title", required=True), ff("description", "Description", "textarea"),
                 ff("location", "Location"), ff("incident_date", "Date", "datetime-local"),
                 ff("severity", "Severity"), ff("status", "Status"), ff("action_taken", "Action taken", "textarea")],
    search_fields=["title"], permission_module="security"))

reg(ResourceConfig(
    "cctv-references", CCTVReference, "CCTV references", group="Security", icon="bi-camera-video",
    columns=[col("Camera", "camera_name"), col("Location", "location"), col("Retention", "retention_days"),
             col("Status", "status")],
    form_fields=[ff("camera_name", "Camera name"), ff("location", "Location"),
                 ff("building_id", "Building", "select", False, opts(Building)),
                 ff("storage_reference", "Storage reference"), ff("retention_days", "Retention (days)", "number"),
                 ff("status", "Status")],
    permission_module="security"))

reg(ResourceConfig(
    "helpdesk-tickets", HelpdeskTicket, "Tickets", group="Helpdesk", icon="bi-life-preserver",
    columns=[col("Ticket", "ticket_number"), col("Title", "title"), col("Category", "category"),
             col("Priority", "priority"), col("Status", "status")],
    form_fields=[ff("ticket_number", "Ticket number"), ff("title", "Title", required=True),
                 ff("category", "Category"), ff("description", "Description", "textarea"),
                 ff("department_id", "Department", "select", False, opts(Department)),
                 ff("assigned_to_id", "Assigned to", "select", False, user_opts),
                 ff("priority", "Priority"), ff("status", "Status"), ff("sla_hours", "SLA hours", "number"),
                 ff("resolution", "Resolution", "textarea")],
    search_fields=["title", "ticket_number"], permission_module="helpdesk"))

reg(ResourceConfig(
    "ticket-comments", TicketComment, "Ticket comments", group="Helpdesk", icon="bi-chat-left-text",
    columns=[col("Ticket", "ticket.ticket_number"), col("Body", "body"), col("Internal", "is_internal")],
    form_fields=[ff("ticket_id", "Ticket", "select", True, opts(HelpdeskTicket, "ticket_number")),
                 ff("body", "Comment", "textarea"), ff("attachment_path", "Attachment"),
                 ff("is_internal", "Internal", "checkbox")],
    permission_module="helpdesk"))

reg(ResourceConfig(
    "notifications", Notification, "Notifications", group="Notifications", icon="bi-bell",
    columns=[col("Recipient", "recipient.username"), col("Title", "title"), col("Channel", "channel"),
             col("Category", "category"), col("Status", "delivery_status")],
    form_fields=[ff("recipient_user_id", "Recipient", "select", True, user_opts), ff("channel", "Channel"),
                 ff("category", "Category"), ff("title", "Title", required=True),
                 ff("message", "Message", "textarea"), ff("delivery_status", "Status")],
    permission_module="notifications"))

reg(ResourceConfig(
    "notification-templates", NotificationTemplate, "Templates", group="Notifications", icon="bi-file-earmark-text",
    columns=[col("Code", "code"), col("Name", "name"), col("Channel", "channel"), col("Subject", "subject")],
    form_fields=[ff("code", "Code"), ff("name", "Name"), ff("channel", "Channel"), ff("subject", "Subject"),
                 ff("body", "Body", "textarea"), ff("variables", "Variables")],
    permission_module="notifications"))

reg(ResourceConfig(
    "announcements", Announcement, "Announcements", group="Notifications", icon="bi-megaphone",
    columns=[col("Title", "title"), col("Audience", "audience"), col("Published", "published_at"),
             col("Active", "is_published")],
    form_fields=[ff("title", "Title", required=True), ff("body", "Body", "textarea"),
                 ff("audience", "Audience"), ff("department_id", "Department", "select", False, opts(Department)),
                 ff("published_at", "Published at", "datetime-local"), ff("expires_at", "Expires at", "datetime-local"),
                 ff("is_published", "Published", "checkbox")],
    search_fields=["title"], permission_module="notifications"))

reg(ResourceConfig(
    "communication-logs", CommunicationLog, "Communication logs", group="Notifications", icon="bi-send",
    columns=[col("Channel", "channel"), col("Recipient", "recipient"), col("Subject", "subject"),
             col("Status", "status"), col("Sent", "sent_at")],
    form_fields=[ff("channel", "Channel"), ff("recipient", "Recipient"), ff("subject", "Subject"),
                 ff("body", "Body", "textarea"), ff("status", "Status"), ff("provider", "Provider")],
    permission_module="notifications"))

reg(ResourceConfig(
    "workflow-rules", WorkflowRule, "Workflow rules", group="Automation", icon="bi-diagram-3",
    columns=[col("Name", "name"), col("Event", "event_key"), col("Action", "action"),
             col("Enabled", "is_enabled"), col("Approval", "requires_approval")],
    form_fields=[ff("name", "Name", required=True), ff("event_key", "Event key", required=True),
                 ff("description", "Description"), ff("action", "Action"),
                 ff("conditions_json", "Conditions (JSON)", "textarea"),
                 ff("is_enabled", "Enabled", "checkbox"), ff("requires_approval", "Requires approval", "checkbox"),
                 ff("retry_count", "Retry count", "number")],
    search_fields=["name", "event_key"], permission_module="automation"))

reg(ResourceConfig(
    "workflow-event-logs", WorkflowEventLog, "Automation log", group="Automation", icon="bi-list-check",
    columns=[col("Event", "event_key"), col("Rule", "rule.name"), col("Status", "status"),
             col("Attempts", "attempts"), col("Message", "message")],
    form_fields=[ff("event_key", "Event key"), ff("rule_id", "Rule", "select", False, opts(WorkflowRule)),
                 ff("status", "Status"), ff("message", "Message", "textarea"), ff("attempts", "Attempts", "number")],
    permission_module="automation", can_create=False, can_edit=False))

reg(ResourceConfig(
    "roles", Role, "Roles", group="Administration", icon="bi-shield-check",
    columns=[col("Code", "code"), col("Name", "name"), col("Description", "description"),
             col("System", "is_system")],
    form_fields=[ff("name", "Name", required=True), ff("code", "Code", required=True),
                 ff("description", "Description"), ff("is_system", "System role", "checkbox")],
    search_fields=["name", "code"], permission_module="administration"))

reg(ResourceConfig(
    "permissions", Permission, "Permissions", group="Administration", icon="bi-key",
    columns=[col("Code", "code"), col("Name", "name"), col("Module", "module")],
    form_fields=[ff("code", "Code", required=True), ff("name", "Name", required=True),
                 ff("module", "Module", required=True), ff("description", "Description")],
    search_fields=["code", "name", "module"], permission_module="administration"))

reg(ResourceConfig(
    "web-filter-rules", WebFilterRule, "Web filter rules", group="Network", icon="bi-shield-slash",
    columns=[col("Name", "name"), col("Domain / Pattern", "domain_pattern"), col("Category", "category"),
             col("Action", "action"), col("Applies To", "applies_to"), col("Hits", "match_count"), col("Active", "is_active")],
    form_fields=[ff("name", "Rule name", required=True), ff("domain_pattern", "Domain pattern", required=True),
                 ff("category", "Category", "select", False, [("social", "Social Media"), ("streaming", "Streaming"), ("gaming", "Gaming"), ("piracy", "Piracy/Torrents"), ("adult", "Adult Content"), ("custom", "Custom")]),
                 ff("action", "Action", "select", False, [("block", "Block (0.0.0.0)"), ("throttle", "Throttle Bandwidth"), ("log", "Log Only")]),
                 ff("applies_to", "Applies to", "select", False, [("students", "Students"), ("guests", "Guests"), ("all", "Everyone")]),
                 ff("active_from_time", "Active from (HH:MM)"), ff("active_to_time", "Active to (HH:MM)"),
                 ff("is_active", "Active", "checkbox"), ff("description", "Description", "textarea")],
    search_fields=["name", "domain_pattern", "category"], permission_module="network"))

reg(ResourceConfig(
    "dns-query-logs", DnsQueryLog, "DNS query logs", group="Network", icon="bi-journal-code",
    columns=[col("Time", "timestamp"), col("Client IP", "client_ip"), col("Domain", "domain"),
             col("Type", "query_type"), col("Verdict", "verdict"), col("Matched Rule", "rule_matched")],
    search_fields=["client_ip", "domain", "verdict"], permission_module="network",
    can_create=False, can_edit=False))

reg(ResourceConfig(
    "radius-sessions", RadiusSession, "Wi-Fi RADIUS sessions", group="Network", icon="bi-wifi",
    columns=[col("Username", "username"), col("Client IP", "framed_ip"), col("MAC", "mac_address"),
             col("Status", "status"), col("Bytes In", "bytes_in"), col("Bytes Out", "bytes_out"), col("Started", "started_at")],
    search_fields=["username", "framed_ip", "mac_address"], permission_module="network",
    can_create=False, can_edit=False))

reg(ResourceConfig(
    "ollama-configs", OllamaConfig, "Ollama configuration", group="Administration", icon="bi-cpu",
    columns=[col("Name", "name"), col("Base URL", "base_url"), col("Active Model", "active_model"),
             col("Temp", "temperature"), col("Student Quota", "student_daily_tokens"), col("Active", "is_active")],
    form_fields=[ff("name", "Config name", required=True), ff("base_url", "Ollama Base URL", required=True),
                 ff("active_model", "Active Model", required=True),
                 ff("temperature", "Temperature (0.0 - 1.0)", "number"),
                 ff("context_length", "Context Length", "number"),
                 ff("student_daily_tokens", "Student Daily Token Quota", "number"),
                 ff("staff_daily_tokens", "Staff Daily Token Quota", "number"),
                 ff("auto_reply_helpdesk", "Auto Reply to Helpdesk Tickets", "checkbox"),
                 ff("is_active", "Active", "checkbox"),
                 ff("system_prompt", "Institutional System Prompt", "textarea")],
    permission_module="administration"))

reg(ResourceConfig(
    "cloud-files", CloudFile, "College cloud files", group="Digital identity", icon="bi-cloud",
    columns=[col("Filename", "original_name"), col("Size (bytes)", "file_size"), col("MIME", "mime_type"),
             col("Downloads", "download_count"), col("Owner", "user.username")],
    search_fields=["original_name", "filename"], permission_module="portal",
    can_create=False))

reg(ResourceConfig(
    "exam-model-answers", ExamModelAnswer, "Exam model answers", group="Examinations", icon="bi-journal-check",
    columns=[col("Exam", "examination.name"), col("Subject", "subject.name"), col("Question No", "question_number"),
             col("Max Marks", "max_marks")],
    form_fields=[ff("question_number", "Question Number", required=True),
                 ff("question_text", "Question Text", "textarea", required=True),
                 ff("max_marks", "Maximum Marks", "number", required=True),
                 ff("model_answer", "Model Answer Key", "textarea", required=True),
                 ff("key_concepts", "Mandatory Key Concepts (comma-separated)", "textarea"),
                 ff("semantic_weight", "Semantic Weight (0.0-1.0)", "number"),
                 ff("keyword_weight", "Keyword Weight (0.0-1.0)", "number")],
    search_fields=["question_number", "question_text"], permission_module="examinations"))

reg(ResourceConfig(
    "automated-evaluations", AutomatedExamEvaluation, "AI exam evaluations", group="Examinations", icon="bi-robot",
    columns=[col("Student", "student.full_name"), col("Subject", "subject.name"), col("Q No", "question_number"),
             col("Marks", "marks_awarded"), col("Max", "max_marks"), col("Similarity", "semantic_similarity"),
             col("Engine", "evaluator_engine")],
    search_fields=["question_number", "feedback"], permission_module="examinations",
    can_create=False))
