"""Master seed script for Apex Institute of Technology & Science ERP.
Populates a comprehensive, professional institutional dataset with 25+ students,
faculty, academics, Wi-Fi policies, DNS logs, RADIUS sessions, Cloud drive files,
campus webmail, helpdesk tickets with AI replies, and DL exam model answers.
"""
from datetime import date, datetime, timedelta
import json
import os
import random

from app import create_app
from app.extensions import db
from app.models.academics import Attendance, CourseSubject, Employee, FacultySubject, Timetable, TimetablePeriod
from app.models.network import BandwidthPolicy
from app.models.campus_apps import (
    AutomatedExamEvaluation,
    CloudFile,
    CloudFolder,
    CloudShare,
    DnsQueryLog,
    ExamModelAnswer,
    MailAttachment,
    MailMessage,
    OllamaConfig,
    OllamaUsageLog,
    RadiusSession,
    WebFilterRule,
)
from app.models.examinations import (
    AnswerBooklet,
    Examination,
    ExamSubject,
    Mark,
)
from app.models.finance import FeeComponent, FeeStructure, Invoice, Payment, StudentFeeAccount
from app.models.notifications import Announcement, HelpdeskTicket, Notification, TicketComment
from app.models.identity import Permission, Role, User, role_permissions, user_roles
from app.models.infrastructure import InventoryItem, Laboratory, MaintenanceTicket
from app.models.institution import (
    AcademicYear,
    Batch,
    Building,
    Campus,
    Course,
    Department,
    Floor,
    Institution,
    Program,
    Room,
    Section,
    Semester,
    Subject,
)
from app.models.it_identity import EmailAccount, IdentityProvider
from app.models.library import LibraryBook, LibraryCopy, LibraryTransaction
from app.models.notifications import Announcement, Notification
from app.models.placement import Company, PlacementApplication, PlacementDrive
from app.models.research import Publication, ResearchProject
from app.models.security import AccessCard, GateEntry, Visitor
from app.models.students import Student, StudentAddress, StudentGuardian
from app.models.transport import TransportAllocation, TransportRoute, TransportStop, TransportVehicle


def run_seed():
    app = create_app()
    with app.app_context():
        print("[*] Initializing database tables...")
        db.create_all()

        # Check if already seeded
        if User.query.filter_by(username="admin").first():
            print("[!] Database appears already seeded (admin user exists). Skipping seed.")
            return

        print("[*] Seeding Roles & Permissions...")
        roles_data = [
            ("admin", "System Administrator", "Full unrestricted access to all ERP modules"),
            ("principal", "Principal / Director", "Executive view and institutional oversight"),
            ("hod", "Head of Department", "Departmental academic and faculty management"),
            ("faculty", "Teaching Faculty", "Classroom attendance, timetable, marks and LMS"),
            ("student", "Student", "Self-service student portal, drive, webmail, and fees"),
            ("parent", "Parent / Guardian", "Ward performance, attendance, and fee payment"),
            ("accountant", "Finance Officer", "Fee collection, receipts, and accounting"),
            ("librarian", "Librarian", "Circulation, cataloging, and book inventory"),
            ("warden", "Hostel Warden", "Hostel occupancy, bed allocation, and gate passes"),
            ("sysadmin", "Network & IT Admin", "DNS, RADIUS, Wi-Fi policies, and Ollama AI"),
        ]
        roles_map = {}
        for code, name, desc in roles_data:
            role = Role(code=code, name=name, description=desc)
            db.session.add(role)
            roles_map[code] = role

        # Create master permissions
        perm_codes = [
            "dashboard.view", "students.view", "students.create", "students.edit", "students.delete",
            "faculty.view", "faculty.create", "faculty.edit", "faculty.delete",
            "academics.view", "academics.edit", "attendance.view", "attendance.mark",
            "examinations.view", "examinations.create", "examinations.evaluate", "examinations.publish",
            "fees.view", "fees.collect", "fees.report",
            "library.view", "library.create", "library.issue", "library.return",
            "hostel.view", "hostel.create", "hostel.allocate",
            "transport.view", "transport.create", "transport.allocate",
            "network.view", "network.manage", "network.policies", "network.services",
            "ai.view", "ai.manage", "ai.test",
            "cloud.view", "cloud.upload", "cloud.share",
            "mail.view", "mail.send",
            "helpdesk.view", "helpdesk.create", "helpdesk.reply", "helpdesk.triage",
            "administration.view", "administration.manage", "reports.view", "reports.run",
            "infrastructure.view", "infrastructure.create", "inventory.view", "inventory.edit",
            "placement.view", "research.view", "accreditation.view", "lms.view", "security.view",
            "digital_identity.view", "digital_identity.create"
        ]
        all_perms = []
        for pcode in perm_codes:
            mod = pcode.split(".")[0]
            p = Permission(code=pcode, name=pcode.replace(".", " ").title(), module=mod, description=f"Permission for {pcode}")
            db.session.add(p)
            all_perms.append(p)
        db.session.flush()

        # Assign perms to admin & sysadmin
        for p in all_perms:
            roles_map["admin"].permissions.append(p)
            roles_map["sysadmin"].permissions.append(p)

        # Faculty perms
        for p in all_perms:
            if p.code.startswith(("faculty", "attendance", "academics", "examinations", "cloud", "mail", "helpdesk", "dashboard", "lms")):
                roles_map["faculty"].permissions.append(p)
                roles_map["hod"].permissions.append(p)

        # Student perms
        for p in all_perms:
            if p.code in ["dashboard.view", "cloud.view", "cloud.upload", "cloud.share", "mail.view", "mail.send", "helpdesk.view", "helpdesk.create", "lms.view", "attendance.view", "examinations.view", "fees.view"]:
                roles_map["student"].permissions.append(p)

        print("[*] Seeding Institution, Campuses, Buildings & Rooms...")
        inst = Institution(
            name="Apex Institute of Technology & Science",
            code="AITS",
            address="Campus Boulevard, Knowledge City",
            city="Bengaluru",
            state="Karnataka",
            pincode="560100",
            phone="+91 80 2852 9000",
            email="info@apex.edu",
            website="https://apex.edu",
            email_domain="campus.local",
            affiliation="Visvesvaraya Technological University (VTU)",
            accreditation="NAAC A++ Grade (CGPA 3.82) • NBA Tier-1",
            established_year=1998,
        )
        db.session.add(inst)
        db.session.flush()

        campuses_data = [
            ("Main Engineering Campus", "MAIN", "Central Tech Zone"),
            ("North Residential Campus", "NORTH", "Hostel & Sports Complex"),
            ("Innovation & Research Park", "RESEARCH", "Advanced Labs & Incubation"),
            ("City Executive Annex", "CITY", "PG & Professional Studies"),
        ]
        campus_objs = []
        for cname, ccode, caddr in campuses_data:
            c = Campus(institution_id=inst.id, name=cname, code=ccode, address=caddr, city="Bengaluru")
            db.session.add(c)
            campus_objs.append(c)
        db.session.flush()

        main_campus = campus_objs[0]

        buildings_data = [
            ("Dr. APJ Abdul Kalam Academic Block", "KALAM", "academic", 4, 1200),
            ("Alan Turing Computing Centre", "TURING", "laboratory", 4, 800),
            ("Sir M. Visvesvaraya Engineering Hall", "SMV", "academic", 3, 900),
            ("Tagore Central Digital Library", "TAGORE", "library", 3, 600),
            ("Aryabhata Residential Complex", "ARYA", "hostel", 5, 500),
            ("Chanakya Management Block", "CHANAKYA", "academic", 3, 400),
        ]
        bldg_objs = []
        for bname, bcode, btype, bfloors, bcap in buildings_data:
            b = Building(
                campus_id=main_campus.id, name=bname, code=bcode,
                building_type=btype, floors_count=bfloors, capacity=bcap,
                construction_year=2015, maintenance_status="good",
            )
            db.session.add(b)
            bldg_objs.append(b)
        db.session.flush()

        # Seed rooms
        rooms_list = []
        for b in bldg_objs[:3]:
            for floor_num in range(1, 4):
                f = Floor(building_id=b.id, number=floor_num, name=f"Floor {floor_num}")
                db.session.add(f)
                db.session.flush()
                for r_idx in range(1, 4):
                    rm = Room(
                        building_id=b.id, floor_id=f.id,
                        room_number=f"{b.code}-{floor_num}0{r_idx}",
                        room_type="classroom" if r_idx < 3 else "smart_lab",
                        capacity=60 if r_idx < 3 else 45,
                        has_projector=True, has_ac=True,
                        network_points=40 if r_idx == 3 else 4,
                        furniture_count=60, is_available=True,
                    )
                    db.session.add(rm)
                    rooms_list.append(rm)
        db.session.flush()

        print("[*] Seeding Departments, Programs, Courses & Curriculum...")
        depts_data = [
            ("Computer Science & Engineering", "CSE", "Dr. Arvind Sharma"),
            ("Artificial Intelligence & Data Science", "AIDS", "Dr. Shalini Mukhopadhyay"),
            ("Electronics & Communication Engineering", "ECE", "Dr. K. S. Venkatesh"),
            ("Mechanical & Mechatronics Engineering", "MECH", "Dr. Rajeshwar Rao"),
            ("Civil & Structural Engineering", "CIVIL", "Dr. Meenakshi Sundaram"),
            ("Management Studies & Analytics", "MBA", "Dr. Anand Joshi"),
        ]
        dept_objs = {}
        for dname, dcode, hod_name in depts_data:
            d = Department(
                institution_id=inst.id, name=dname, code=dcode,
                building_id=bldg_objs[0].id if dcode in ["CSE", "AIDS"] else bldg_objs[1].id,
                email=f"{dcode.lower()}@campus.local", phone="+91 80 2852 910" + str(len(dept_objs)),
                established_year=2000,
            )
            db.session.add(d)
            dept_objs[dcode] = d
        db.session.flush()

        # Programs & Courses
        prog_ug = Program(department_id=dept_objs["CSE"].id, name="Bachelor of Technology", code="BTECH", level="UG")
        prog_pg = Program(department_id=dept_objs["MBA"].id, name="Master of Business Administration", code="MBA", level="PG")
        db.session.add_all([prog_ug, prog_pg])
        db.session.flush()

        courses_data = [
            ("CSE", prog_ug.id, "BTECH-CSE", "B.Tech Computer Science & Engineering", "B.Tech", 4, 8, 160, 180),
            ("AIDS", prog_ug.id, "BTECH-AIDS", "B.Tech Artificial Intelligence & Data Science", "B.Tech", 4, 8, 160, 120),
            ("ECE", prog_ug.id, "BTECH-ECE", "B.Tech Electronics & Communication", "B.Tech", 4, 8, 160, 120),
            ("MECH", prog_ug.id, "BTECH-MECH", "B.Tech Mechanical Engineering", "B.Tech", 4, 8, 160, 90),
            ("MBA", prog_pg.id, "MBA-CORE", "Master of Business Administration", "MBA", 2, 4, 100, 60),
        ]
        course_objs = {}
        for dcode, pid, ccode, cname, deg, dur, sems, creds, intk in courses_data:
            c = Course(
                department_id=dept_objs[dcode].id, program_id=pid,
                code=ccode, name=cname, degree_type=deg,
                duration_years=dur, total_semesters=sems, total_credits=creds, intake=intk,
                regulation="R2024", description=f"Comprehensive {deg} curriculum under AICTE/VTU norms",
            )
            db.session.add(c)
            course_objs[dcode] = c
        db.session.flush()

        # Academic Years, Semesters, Batches, Sections
        ay = AcademicYear(name="2025-2026", start_date=date(2025, 8, 1), end_date=date(2026, 7, 31), is_current=True)
        db.session.add(ay)
        db.session.flush()

        semesters = []
        for snum in range(1, 9):
            s = Semester(
                academic_year_id=ay.id, number=snum, name=f"Semester {snum}",
                start_date=date(2025, 8, 1) if snum % 2 != 0 else date(2026, 1, 15),
                end_date=date(2025, 12, 20) if snum % 2 != 0 else date(2026, 5, 30),
                is_current=(snum == 5),
            )
            db.session.add(s)
            semesters.append(s)
        db.session.flush()

        # Batches
        batch_cse_2023 = Batch(course_id=course_objs["CSE"].id, name="2023-2027", start_year=2023, end_year=2027, current_semester=5)
        batch_aids_2023 = Batch(course_id=course_objs["AIDS"].id, name="2023-2027", start_year=2023, end_year=2027, current_semester=5)
        batch_ece_2023 = Batch(course_id=course_objs["ECE"].id, name="2023-2027", start_year=2023, end_year=2027, current_semester=5)
        db.session.add_all([batch_cse_2023, batch_aids_2023, batch_ece_2023])
        db.session.flush()

        sec_cse_a = Section(batch_id=batch_cse_2023.id, name="A", semester_number=5, strength=60, room_id=rooms_list[0].id)
        sec_cse_b = Section(batch_id=batch_cse_2023.id, name="B", semester_number=5, strength=60, room_id=rooms_list[1].id)
        sec_aids_a = Section(batch_id=batch_aids_2023.id, name="A", semester_number=5, strength=60, room_id=rooms_list[2].id)
        db.session.add_all([sec_cse_a, sec_cse_b, sec_aids_a])
        db.session.flush()

        # Subjects
        subjects_data = [
            ("CSE", "CS501", "Operating Systems & Kernel Architecture", 5, 4, "core", 3, 2),
            ("CSE", "CS502", "Database Management Systems & SQL", 5, 4, "core", 3, 2),
            ("CSE", "CS503", "Design & Analysis of Algorithms", 5, 4, "core", 4, 0),
            ("CSE", "CS504", "Computer Networks & TCP/IP Protocols", 5, 4, "core", 3, 2),
            ("AIDS", "AI501", "Machine Learning & Deep Neural Networks", 5, 4, "core", 3, 2),
            ("AIDS", "AI502", "Natural Language Processing & Large Models", 5, 3, "core", 3, 0),
            ("ECE", "EC501", "Digital Signal Processing & Microcontrollers", 5, 4, "core", 3, 2),
        ]
        subj_objs = {}
        for dcode, scode, sname, sem_num, creds, stype, th, pr in subjects_data:
            sb = Subject(
                course_id=course_objs[dcode].id, department_id=dept_objs[dcode].id,
                code=scode, name=sname, semester_number=sem_num, credits=creds,
                subject_type=stype, theory_hours=th, practical_hours=pr,
                internal_max=40, external_max=60, pass_mark=40,
            )
            db.session.add(sb)
            subj_objs[scode] = sb
        db.session.flush()

        print("[*] Seeding Staff, Faculty & Admin Users...")
        # Core Users: admin, sysadmin, faculty, students
        admin_user = User(
            username="admin", email="admin@campus.local", full_name="Institutional Super Administrator",
            is_active=True, is_superuser=True, phone="+91 98450 11111",
        )
        admin_user.set_password("Password@123")
        admin_user.roles.append(roles_map["admin"])
        db.session.add(admin_user)

        sysadmin_user = User(
            username="sysadmin", email="sysadmin@campus.local", full_name="Campus Network Administrator",
            is_active=True, is_superuser=False, phone="+91 98450 22222",
        )
        sysadmin_user.set_password("Password@123")
        sysadmin_user.roles.append(roles_map["sysadmin"])
        db.session.add(sysadmin_user)

        # Faculty list
        faculty_roster = [
            ("hod_cse", "Dr. Arvind Sharma", "hod.cse@campus.local", "CSE", "Professor & HOD", "EMP-CS-001"),
            ("faculty_ml", "Dr. Priya Raman", "priya.raman@campus.local", "AIDS", "Associate Professor", "EMP-AI-002"),
            ("faculty_db", "Prof. Rajesh Kumar", "rajesh.kumar@campus.local", "CSE", "Assistant Professor", "EMP-CS-003"),
            ("faculty_net", "Prof. Sneha Patel", "sneha.patel@campus.local", "CSE", "Assistant Professor", "EMP-CS-004"),
            ("faculty_ece", "Dr. K. S. Venkatesh", "venkatesh.ks@campus.local", "ECE", "Professor & HOD", "EMP-EC-005"),
            ("librarian", "Mrs. Shobha Iyer", "librarian@campus.local", "CSE", "Chief Librarian", "EMP-LB-006"),
            ("warden", "Mr. Ramesh Babu", "warden@campus.local", "MECH", "Hostel Warden", "EMP-HS-007"),
            ("accountant", "Mr. Vijay Mehta", "accountant@campus.local", "MBA", "Senior Finance Officer", "EMP-FN-008"),
        ]
        faculty_users = {}
        employee_objs = {}
        for uname, fname, uemail, dcode, desig, emp_code in faculty_roster:
            u = User(username=uname, email=uemail, full_name=fname, is_active=True, phone="+91 98450 33333")
            u.set_password("Password@123")
            u.roles.append(roles_map["hod" if "HOD" in desig else ("accountant" if "Finance" in desig else ("librarian" if "Librarian" in desig else "faculty"))])
            db.session.add(u)
            db.session.flush()
            faculty_users[uname] = u

            emp = Employee(
                user_id=u.id, employee_id=emp_code, full_name=fname,
                department_id=dept_objs[dcode].id, designation=desig,
                is_teaching=("Librarian" not in desig and "Finance" not in desig),
                email=uemail, phone="+91 98450 33333", experience_years=8.5,
                max_weekly_hours=18,
            )
            db.session.add(emp)
            db.session.flush()
            employee_objs[uname] = emp

        # Timetable periods
        p1 = TimetablePeriod(name="Period 1", start_time="09:00", end_time="10:00", order=1, is_break=False)
        p2 = TimetablePeriod(name="Period 2", start_time="10:00", end_time="11:00", order=2, is_break=False)
        p3 = TimetablePeriod(name="Period 3", start_time="11:15", end_time="12:15", order=3, is_break=False)
        p4 = TimetablePeriod(name="Period 4", start_time="13:30", end_time="14:30", order=4, is_break=False)
        db.session.add_all([p1, p2, p3, p4])
        db.session.flush()

        # Connect HOD to Department
        dept_objs["CSE"].hod_id = employee_objs["hod_cse"].id
        sec_cse_a.class_advisor_id = employee_objs["faculty_db"].id

        # Faculty allocations
        fa1 = FacultySubject(employee_id=employee_objs["faculty_db"].id, subject_id=subj_objs["CS502"].id, section_id=sec_cse_a.id, academic_year_id=ay.id, is_primary=True)
        fa2 = FacultySubject(employee_id=employee_objs["faculty_net"].id, subject_id=subj_objs["CS504"].id, section_id=sec_cse_a.id, academic_year_id=ay.id, is_primary=True)
        fa3 = FacultySubject(employee_id=employee_objs["faculty_ml"].id, subject_id=subj_objs["AI501"].id, section_id=sec_aids_a.id, academic_year_id=ay.id, is_primary=True)
        db.session.add_all([fa1, fa2, fa3])
        db.session.flush()

        # Timetable slots
        for d_num in range(1, 6):
            t1 = Timetable(
                day_of_week=d_num, subject_id=subj_objs["CS502"].id,
                employee_id=employee_objs["faculty_db"].id, section_id=sec_cse_a.id,
                room_id=rooms_list[0].id, period_id=p1.id, academic_year_id=ay.id,
            )
            t2 = Timetable(
                day_of_week=d_num, subject_id=subj_objs["CS504"].id,
                employee_id=employee_objs["faculty_net"].id, section_id=sec_cse_a.id,
                room_id=rooms_list[0].id, period_id=p2.id, academic_year_id=ay.id,
            )
            db.session.add_all([t1, t2])
        db.session.flush()

        print("[*] Seeding 25 Detailed Students, Fee Invoices & Attendance...")
        student_data = [
            ("aarav_sharma", "Aarav Sharma", "aarav.sharma@student.campus.local", "CSE", sec_cse_a.id, "M", "AITS23CS001", "101"),
            ("ananya_iyer", "Ananya Iyer", "ananya.iyer@student.campus.local", "CSE", sec_cse_a.id, "F", "AITS23CS002", "102"),
            ("rohan_verma", "Rohan Verma", "rohan.verma@student.campus.local", "CSE", sec_cse_a.id, "M", "AITS23CS003", "103"),
            ("diya_nair", "Diya Nair", "diya.nair@student.campus.local", "CSE", sec_cse_a.id, "F", "AITS23CS004", "104"),
            ("karthik_rajan", "Karthik Rajan", "karthik.rajan@student.campus.local", "CSE", sec_cse_a.id, "M", "AITS23CS005", "105"),
            ("sneha_kulkarni", "Sneha Kulkarni", "sneha.kulkarni@student.campus.local", "CSE", sec_cse_a.id, "F", "AITS23CS006", "106"),
            ("vikram_aditya", "Vikram Aditya", "vikram.aditya@student.campus.local", "CSE", sec_cse_a.id, "M", "AITS23CS007", "107"),
            ("pooja_reddy", "Pooja Reddy", "pooja.reddy@student.campus.local", "CSE", sec_cse_a.id, "F", "AITS23CS008", "108"),
            ("arjun_menon", "Arjun Menon", "arjun.menon@student.campus.local", "CSE", sec_cse_a.id, "M", "AITS23CS009", "109"),
            ("tanvi_joshi", "Tanvi Joshi", "tanvi.joshi@student.campus.local", "CSE", sec_cse_a.id, "F", "AITS23CS010", "110"),
            ("varun_teja", "Varun Teja", "varun.teja@student.campus.local", "AIDS", sec_aids_a.id, "M", "AITS23AI001", "201"),
            ("rhea_sen", "Rhea Sen", "rhea.sen@student.campus.local", "AIDS", sec_aids_a.id, "F", "AITS23AI002", "202"),
            ("manish_pandey", "Manish Pandey", "manish.pandey@student.campus.local", "AIDS", sec_aids_a.id, "M", "AITS23AI003", "203"),
            ("meera_krishna", "Meera Krishna", "meera.krishna@student.campus.local", "AIDS", sec_aids_a.id, "F", "AITS23AI004", "204"),
            ("aditya_gupta", "Aditya Gupta", "aditya.gupta@student.campus.local", "AIDS", sec_aids_a.id, "M", "AITS23AI005", "205"),
            ("neha_sharma", "Neha Sharma", "neha.sharma@student.campus.local", "CSE", sec_cse_b.id, "F", "AITS23CS051", "151"),
            ("siddharth_jain", "Siddharth Jain", "siddharth.jain@student.campus.local", "CSE", sec_cse_b.id, "M", "AITS23CS052", "152"),
            ("anushka_patil", "Anushka Patil", "anushka.patil@student.campus.local", "CSE", sec_cse_b.id, "F", "AITS23CS053", "153"),
            ("harsh_vardhan", "Harsh Vardhan", "harsh.vardhan@student.campus.local", "CSE", sec_cse_b.id, "M", "AITS23CS054", "154"),
            ("shreya_ghosh", "Shreya Ghosh", "shreya.ghosh@student.campus.local", "CSE", sec_cse_b.id, "F", "AITS23CS055", "155"),
            ("rahul_deshmukh", "Rahul Deshmukh", "rahul.deshmukh@student.campus.local", "CSE", sec_cse_a.id, "M", "AITS23CS011", "111"),
            ("divya_bhat", "Divya Bhat", "divya.bhat@student.campus.local", "CSE", sec_cse_a.id, "F", "AITS23CS012", "112"),
            ("tarun_kumar", "Tarun Kumar", "tarun.kumar@student.campus.local", "CSE", sec_cse_a.id, "M", "AITS23CS013", "113"),
            ("swati_mishra", "Swati Mishra", "swati.mishra@student.campus.local", "CSE", sec_cse_a.id, "F", "AITS23CS014", "114"),
            ("akash_singh", "Akash Singh", "akash.singh@student.campus.local", "CSE", sec_cse_a.id, "M", "AITS23CS015", "115"),
        ]

        student_objs = []
        for s_idx, (s_uname, s_name, s_email, s_dcode, s_sec_id, s_gender, s_adm, s_roll) in enumerate(student_data):
            u_stud = User(
                username=s_uname, email=s_email, full_name=s_name,
                is_active=True, phone=f"+91 98765 43{s_idx:03d}",
            )
            u_stud.set_password("Password@123")
            u_stud.roles.append(roles_map["student"])
            db.session.add(u_stud)
            db.session.flush()

            st = Student(
                user_id=u_stud.id,
                admission_number=s_adm,
                registration_number=f"REG-{s_adm}",
                university_reg_number=f"1AT23CS{s_idx+1:03d}",
                full_name=s_name,
                gender=s_gender,
                date_of_birth=date(2005, random.randint(1, 12), random.randint(1, 28)),
                blood_group=random.choice(["O+", "A+", "B+", "AB+"]),
                email=s_email,
                phone=u_stud.phone,
                department_id=dept_objs[s_dcode].id,
                course_id=course_objs[s_dcode].id,
                batch_id=batch_cse_2023.id if s_dcode == "CSE" else batch_aids_2023.id,
                section_id=s_sec_id,
                current_year=3,
                current_semester=5,
                roll_number=s_roll,
                admission_date=date(2023, 8, 15),
                category="General",
                quota="Merit",
                lifecycle_status="active",
                is_hosteller=(s_idx % 3 == 0),
                uses_transport=(s_idx % 2 == 0),
            )
            db.session.add(st)
            db.session.flush()
            student_objs.append(st)

            # Digital Identity Email account
            em_acc = EmailAccount(
                user_id=u_stud.id,
                email_address=s_email,
                account_type="student",
                mailbox_quota_mb=1024,
                is_active=True,
            )
            db.session.add(em_acc)

            # Smart RFID Access Card
            card = AccessCard(
                card_number=f"CARD-2023-{s_idx+1:04d}",
                student_id=st.id,
                holder_type="student",
                rfid_tag=f"RFID-2023-{s_idx+1:04d}",
                is_active=True,
                issued_on=date.today() - timedelta(days=200),
                valid_to=date.today() + timedelta(days=800),
            )
            db.session.add(card)

            # Fee Account, Invoice & Payment
            tuition_amount = 75000.0
            paid_amount = 75000.0 if s_idx % 4 != 0 else 40000.0  # Some students have balance
            sfa = StudentFeeAccount(
                student_id=st.id,
                total_fee=tuition_amount,
                total_paid=paid_amount,
                balance=tuition_amount - paid_amount,
                is_cleared=(tuition_amount == paid_amount),
            )
            db.session.add(sfa)

            inv = Invoice(
                invoice_number=f"INV-2025-{s_idx+1:04d}",
                student_id=st.id,
                academic_year_id=ay.id,
                semester_number=5,
                description="Semester 5 Tuition, Lab, and Tech Amenities Fee",
                amount=tuition_amount,
                paid_amount=paid_amount,
                due_date=date(2025, 10, 15),
                status="paid" if tuition_amount == paid_amount else "partial",
            )
            db.session.add(inv)
            db.session.flush()

            if paid_amount > 0:
                pmt = Payment(
                    receipt_number=f"RCP-2025-{s_idx+1:04d}",
                    student_id=st.id,
                    invoice_id=inv.id,
                    amount=paid_amount,
                    method="upi" if s_idx % 2 == 0 else "netbanking",
                    transaction_ref=f"UPI{random.randint(100000000, 999999999)}",
                    paid_on=datetime.utcnow() - timedelta(days=random.randint(10, 45)),
                    status="success",
                )
                db.session.add(pmt)

            # Attendance records across past 15 working days
            # Student 4 (Diya) has low attendance to trigger shortages alert
            attend_prob = 0.65 if s_idx == 3 else 0.92
            for day_offset in range(1, 16):
                att_date = date.today() - timedelta(days=day_offset)
                if att_date.weekday() < 5:  # Mon-Fri
                    is_present = (random.random() < attend_prob)
                    att = Attendance(
                        student_id=st.id,
                        subject_id=subj_objs["CS504"].id if s_dcode == "CSE" else subj_objs["AI501"].id,
                        section_id=s_sec_id,
                        attendance_date=att_date,
                        period_id=p1.id,
                        status="present" if is_present else "absent",
                    )
                    db.session.add(att)
        db.session.flush()

        print("[*] Seeding Campus Wi-Fi Policies, DNS Filtering & Bandwidth...")
        wifi_rules = [
            ("Block Instagram", "*.instagram.com", "social", "block", "students", True),
            ("Block Facebook", "*.facebook.com", "social", "block", "students", True),
            ("Block TikTok", "*.tiktok.com", "social", "block", "students", True),
            ("Block Snapchat", "*.snapchat.com", "social", "block", "students", True),
            ("Block Twitter / X", "*.x.com", "social", "block", "students", True),
            ("Throttle Steam Gaming", "*.steamcommunity.com", "gaming", "throttle", "students", True),
            ("Throttle Roblox Gaming", "*.roblox.com", "gaming", "throttle", "students", True),
            ("Throttle Epic Games", "*.epicgames.com", "gaming", "throttle", "students", True),
            ("Block PirateBay", "*.thepiratebay.org", "piracy", "block", "all", True),
            ("Block 1337x", "*.1337x.to", "piracy", "block", "all", True),
            ("Block Adult Domains", "*porn*", "adult", "block", "all", True),
            ("Block Gambling", "*gambling*", "custom", "block", "all", True),
            ("Allow GitHub", "*.github.com", "custom", "allow", "all", True),
            ("Allow StackOverflow", "*.stackoverflow.com", "custom", "allow", "all", True),
            ("Allow ArXiv Research", "*.arxiv.org", "custom", "allow", "all", True),
            ("Campus Intranet Override", "*.campus.local", "custom", "allow", "all", True),
        ]
        for r_name, r_pat, r_cat, r_act, r_appl, r_actv in wifi_rules:
            rule = WebFilterRule(
                name=r_name,
                domain_pattern=r_pat,
                category=r_cat,
                action=r_act,
                applies_to=r_appl,
                is_active=r_actv,
                description=f"Institutional Wi-Fi firewall rule for {r_pat}",
            )
            db.session.add(rule)

        bw_policies = [
            ("Student Standard Wi-Fi", 15360, 5120, 2, "06:00-22:00"),
            ("Faculty Priority Access", 102400, 51200, 5, "24x7"),
            ("Laboratory High-Speed Gig", 256000, 102400, 10, "24x7"),
            ("Guest / Visitor Limited", 5120, 2048, 1, "08:00-18:00"),
        ]
        for pname, d_kbps, u_kbps, dev_lim, sched in bw_policies:
            bw = BandwidthPolicy(
                name=pname,
                download_kbps=d_kbps,
                upload_kbps=u_kbps,
                device_limit=dev_lim,
                access_schedule=sched,
            )
            db.session.add(bw)

        # Seed DNS Query Logs
        dns_samples = [
            ("10.0.10.105", "api.github.com", "A", "ALLOWED", "Allow GitHub", "140.82.121.6"),
            ("10.0.10.108", "portal.campus.local", "A", "LOCAL_OVERRIDE", "Campus Intranet Override", "127.0.0.1"),
            ("10.0.10.112", "instagram.com", "A", "BLOCKED", "Block Instagram", "0.0.0.0"),
            ("10.0.10.115", "thepiratebay.org", "A", "BLOCKED", "Block PirateBay", "0.0.0.0"),
            ("10.0.10.120", "stackoverflow.com", "A", "ALLOWED", "Allow StackOverflow", "151.101.65.69"),
            ("10.0.10.125", "cloud.campus.local", "A", "LOCAL_OVERRIDE", "Campus Intranet Override", "127.0.0.1"),
        ]
        for cl_ip, q_dom, q_type, q_verd, q_rule, q_resp in dns_samples:
            dlog = DnsQueryLog(
                client_ip=cl_ip,
                domain=q_dom,
                query_type=q_type,
                verdict=q_verd,
                rule_matched=q_rule,
                response_ip=q_resp,
            )
            db.session.add(dlog)

        # Seed RADIUS Sessions
        rad_sessions = [
            ("aarav_sharma", "AA:BB:CC:11:22:33", "10.0.10.105", "10.0.0.254", 1024 * 1024 * 450, 1024 * 1024 * 85),
            ("faculty_ml", "DD:EE:FF:44:55:66", "10.0.10.106", "10.0.0.254", 1024 * 1024 * 1250, 1024 * 1024 * 450),
            ("rohan_verma", "11:22:33:AA:BB:CC", "10.0.10.107", "10.0.0.254", 1024 * 1024 * 310, 1024 * 1024 * 45),
        ]
        for uname, mac, f_ip, nas_ip, b_in, b_out in rad_sessions:
            rs = RadiusSession(
                username=uname,
                mac_address=mac,
                framed_ip=f_ip,
                nas_ip=nas_ip,
                acct_session_id=f"RAD-SESS-{random.randint(10000, 99999)}",
                bytes_in=b_in,
                bytes_out=b_out,
                status="active",
            )
            db.session.add(rs)

        print("[*] Seeding Ollama AI Configuration & Knowledge Base...")
        ollama_cfg = OllamaConfig(
            name="Primary Campus Ollama",
            base_url="http://localhost:11434",
            active_model="llama3:8b",
            temperature=0.7,
            top_p=0.9,
            top_k=40,
            context_length=4096,
            student_daily_tokens=15000,
            staff_daily_tokens=80000,
            allow_student_access=True,
            allow_staff_access=True,
            auto_reply_helpdesk=True,
            auto_reply_confidence_threshold=0.70,
            is_active=True,
            system_prompt="You are Antigravity Institutional AI Assistant for Apex Institute of Technology & Science. Provide accurate, professional assistance on campus services, Wi-Fi policies, exams, drive, and attendance.",
        )
        db.session.add(ollama_cfg)

        print("[*] Seeding Examination & NLP/Deep Learning Model Answers...")
        exam_odd = Examination(
            name="Odd Semester End Examinations 2026",
            exam_type="semester",
            academic_year_id=ay.id,
            semester_number=5,
            start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 18),
            registration_deadline=date(2026, 11, 25),
            exam_fee=1500.0,
            is_published=True,
            instructions="Candidates must possess institutional ID card and hall ticket. Electronic gadgets prohibited.",
        )
        db.session.add(exam_odd)
        db.session.flush()

        es1 = ExamSubject(examination_id=exam_odd.id, subject_id=subj_objs["CS504"].id, exam_date=date(2026, 12, 2), session="FN", max_marks=100)
        es2 = ExamSubject(examination_id=exam_odd.id, subject_id=subj_objs["CS502"].id, exam_date=date(2026, 12, 5), session="FN", max_marks=100)
        es3 = ExamSubject(examination_id=exam_odd.id, subject_id=subj_objs["AI501"].id, exam_date=date(2026, 12, 8), session="FN", max_marks=100)
        db.session.add_all([es1, es2, es3])
        db.session.flush()

        # Model Answer Keys with Rubrics & Concepts
        ma1 = ExamModelAnswer(
            examination_id=exam_odd.id,
            subject_id=subj_objs["CS504"].id,
            question_number="Q1",
            question_text="Explain the Domain Name System (DNS) resolution hierarchy and message exchange flow between root servers, TLD servers, and authoritative nameservers.",
            max_marks=10.0,
            model_answer="""The Domain Name System (DNS) is a hierarchical distributed naming system for computers and services on the Internet. 
Resolution begins when the client resolver checks its local cache. If unfulfilled, it sends a recursive query to the local DNS recursive resolver.
The resolver queries a Root Nameserver, which directs it to the Top-Level Domain (TLD) nameserver (e.g., .com or .org).
The TLD server directs the query to the Authoritative Nameserver responsible for the domain zone.
The authoritative server returns the resource record (A, AAAA, CNAME) back to the resolver, which caches it according to TTL and delivers the IP address to the client.
DNS operates primarily over UDP port 53 for standard queries to minimize latency, falling back to TCP port 53 when response payload exceeds 512 bytes or during zone transfers.""",
            key_concepts="root nameserver, tld server, authoritative nameserver, recursive query, iterative query, local cache, udp port 53, ttl, resource record, resolver",
            rubrics_json=json.dumps({
                "concept_coverage": 4.0,
                "flow_explanation": 3.0,
                "protocol_ports": 2.0,
                "accuracy": 1.0,
            }),
            semantic_weight=0.6,
            keyword_weight=0.4,
        )

        ma2 = ExamModelAnswer(
            examination_id=exam_odd.id,
            subject_id=subj_objs["CS502"].id,
            question_number="Q2",
            question_text="Describe ACID properties in relational database management systems and contrast Pessimistic vs Optimistic concurrency control.",
            max_marks=10.0,
            model_answer="""ACID properties ensure reliable processing of database transactions:
1. Atomicity: All operations within a transaction succeed completely or none are applied (all-or-nothing rollback).
2. Consistency: Database transitions from one valid state to another, preserving integrity constraints.
3. Isolation: Concurrent execution leaves the system in the same state as serial execution (using isolation levels like Read Committed, Repeatable Read, Serializable).
4. Durability: Once committed, changes survive system crashes and power failures via write-ahead logging (WAL).
Concurrency Control:
Pessimistic concurrency control acquires locks (Shared or Exclusive) assuming conflicts are frequent, preventing simultaneous writes and causing lock contention or deadlocks.
Optimistic concurrency control assumes conflicts are rare; transactions execute without locks and validate during commit phase; if a conflict is detected, the transaction aborts and retries.""",
            key_concepts="atomicity, consistency, isolation, durability, all or nothing, write ahead log, serializable, shared lock, exclusive lock, pessimistic, optimistic, validation phase",
            rubrics_json=json.dumps({
                "acid_definition": 4.0,
                "concurrency_comparison": 4.0,
                "technical_precision": 2.0,
            }),
            semantic_weight=0.6,
            keyword_weight=0.4,
        )

        ma3 = ExamModelAnswer(
            examination_id=exam_odd.id,
            subject_id=subj_objs["AI501"].id,
            question_number="Q3",
            question_text="Explain the causes of overfitting in deep neural networks and evaluate four architectural regularization techniques to mitigate it.",
            max_marks=10.0,
            model_answer="""Overfitting occurs when a machine learning model learns spurious noise and specific idiosyncrasies in the training set rather than the underlying generalizable data distribution, resulting in high training accuracy but poor validation performance (high variance).
Mitigation techniques:
1. Dropout: Randomly deactivates a fraction (p) of neurons during forward pass in training, preventing co-adaptation of feature detectors and simulating an ensemble.
2. L1/L2 Weight Regularization (Weight Decay): Penalizes large weights by adding norm terms to the loss function (L2 penalizes squared Euclidean norm, driving weights smoothly toward zero).
3. Early Stopping: Halts training when validation loss stops improving over a predefined patience window, preventing overfitting to late training epochs.
4. Data Augmentation: Synthetically expands the dataset using spatial transforms, jitter, or noise, exposing the network to invariant representations.""",
            key_concepts="overfitting, generalization, high variance, dropout, l2 regularization, weight decay, early stopping, data augmentation, patience, co-adaptation",
            rubrics_json=json.dumps({
                "definition_causes": 3.0,
                "regularization_methods": 5.0,
                "mathematical_insight": 2.0,
            }),
            semantic_weight=0.65,
            keyword_weight=0.35,
        )
        db.session.add_all([ma1, ma2, ma3])
        db.session.flush()

        # Seed Sample Automated Exam Evaluation for Student 1 (Aarav Sharma)
        sample_student_ans = """DNS resolution is a hierarchical distributed process to convert domain names to IP addresses. 
The client resolver first checks the local cache. If missing, it contacts the local recursive resolver.
The recursive resolver queries a Root Nameserver, which points to the TLD nameserver like .com.
The TLD server provides the Authoritative Nameserver IP. The authoritative server provides the actual IP address record.
DNS runs over UDP port 53 for speed, and caches responses with a TTL value."""
        
        auto_eval = AutomatedExamEvaluation(
            examination_id=exam_odd.id,
            subject_id=subj_objs["CS504"].id,
            student_id=student_objs[0].id,
            question_number="Q1",
            student_answer=sample_student_ans,
            marks_awarded=9.2,
            max_marks=10.0,
            semantic_similarity=0.91,
            keyword_coverage=0.85,
            matched_keywords=json.dumps(["root nameserver", "tld server", "authoritative nameserver", "local cache", "udp port 53", "ttl", "resolver"]),
            missing_keywords=json.dumps(["iterative query", "resource record"]),
            feedback="Strong conceptual explanation covering hierarchy, resolver flow, UDP port 53, and TTL caching. Minor: expand on iterative query distinction.",
            evaluator_engine="local_dl_tfidf",
            confidence_score=0.94,
            is_verified_by_examiner=True,
            verified_by_user_id=faculty_users["faculty_net"].id,
        )
        db.session.add(auto_eval)

        # Mark in Mark table
        mark_entry = Mark(
            student_id=student_objs[0].id,
            subject_id=subj_objs["CS504"].id,
            examination_id=exam_odd.id,
            assessment_type="external",
            marks_obtained=92.0,
            max_marks=100,
            is_approved=True,
        )
        db.session.add(mark_entry)

        print("[*] Seeding Campus Cloud Drive (Folders & Shared Files)...")
        f1 = CloudFolder(user_id=faculty_users["faculty_ml"].id, name="AI_Deep_Learning_Lecture_Notes", color="#2563eb")
        f2 = CloudFolder(user_id=faculty_users["faculty_net"].id, name="Computer_Networks_Wireshark_Labs", color="#16a34a")
        f3 = CloudFolder(user_id=student_objs[0].user_id, name="My_Semester5_Assignments", color="#d97706")
        db.session.add_all([f1, f2, f3])
        db.session.flush()

        # Cloud files
        cf1 = CloudFile(
            user_id=faculty_users["faculty_ml"].id,
            folder_id=f1.id,
            filename="CS501_Transformer_Architecture_Guide.pdf",
            original_name="CS501_Transformer_Architecture_Guide.pdf",
            file_path="uploads/cloud/CS501_Transformer_Architecture_Guide.pdf",
            file_size=4194304,
            mime_type="application/pdf",
            is_starred=True,
        )
        cf2 = CloudFile(
            user_id=faculty_users["faculty_net"].id,
            folder_id=f2.id,
            filename="TCP_Handshake_Packet_Capture.pcapng",
            original_name="TCP_Handshake_Packet_Capture.pcapng",
            file_path="uploads/cloud/TCP_Handshake_Packet_Capture.pcapng",
            file_size=1548200,
            mime_type="application/vnd.tcpdump.pcap",
            is_starred=False,
        )
        db.session.add_all([cf1, cf2])
        db.session.flush()

        # Share cf1 with all students
        cshare = CloudShare(
            file_id=cf1.id,
            shared_by_user_id=faculty_users["faculty_ml"].id,
            shared_with_role="student",
            access_level="view",
            is_public_campus_link=True,
            share_token="campus-ai-transformers-2026",
        )
        db.session.add(cshare)

        print("[*] Seeding Campus Webmail Messages...")
        m1 = MailMessage(
            sender_email="sysadmin@campus.local",
            sender_name="Campus Network Administrator",
            recipient_email="aarav.sharma@student.campus.local",
            subject="Welcome to Apex Campus Network & Self-Hosted Services",
            body_text="Dear Aarav, your institutional cloud drive quota (10GB) and campus webmail account have been activated. Use your credentials for RADIUS Wi-Fi (802.1X) authentication throughout Kalam and Turing blocks.",
            folder="inbox",
            is_read=True,
            is_starred=True,
        )
        m2 = MailMessage(
            sender_email="hod.cse@campus.local",
            sender_name="Dr. Arvind Sharma (HOD CSE)",
            recipient_email="aarav.sharma@student.campus.local",
            subject="Invitation: Annual Apex AI & Systems Hackathon 2026",
            body_text="All 3rd and 4th year CSE/AIDS students are invited to register teams for the 36-hour hackathon focusing on Local LLMs and Edge AI. Problem statements will be released next Monday.",
            folder="inbox",
            is_read=False,
            is_starred=False,
        )
        m3 = MailMessage(
            sender_email="aarav.sharma@student.campus.local",
            sender_name="Aarav Sharma",
            recipient_email="priya.raman@campus.local",
            subject="Doubt Clarification: Loss function in Transformer attention heads",
            body_text="Respected Professor Raman, I had a quick question regarding cross-entropy vs label smoothing in multi-head attention decoders. Could I meet you tomorrow during consultation hours?",
            folder="sent",
            is_read=True,
        )
        db.session.add_all([m1, m2, m3])

        print("[*] Seeding Helpdesk Tickets with AI Auto-Replies...")
        ai_reply_1 = """Hello Aarav! 
Based on our campus network monitoring, AP-KALAM-2F experienced channel congestion on 2.4GHz channel 6 between 10:45 AM and 11:30 AM due to high concurrent client handoffs.
We have dynamically adjusted the channel power and migrated student devices to the 5GHz SSID (Apex_Student_5G). 
Please re-authenticate with your RADIUS credentials on Apex_Student_5G. If drops persist, let us know!
-- Antigravity Institutional AI Support"""

        t1 = HelpdeskTicket(
            ticket_number="HD-2026-00101",
            raised_by_id=student_objs[0].user_id,
            category="network",
            priority="high",
            status="resolved",
            title="Wi-Fi disconnecting intermittently in Kalam Block 2nd Floor",
            description="Whenever I connect to AP-KALAM-2F around 11 AM, the connection drops every 5 minutes and prompts for re-authentication.",
            resolution=ai_reply_1,
            resolved_at=datetime.utcnow() - timedelta(hours=3),
        )
        ai_reply_2 = """Hello Ananya!
Campus institutional licenses for JetBrains tools and MATLAB are available under your @student.campus.local email address.
1. For JetBrains: Register directly at jetbrains.com/community/education using your campus email.
2. For MATLAB: Access our campus license key via the Digital Identity portal or visit Turing Block Room 201.
We have notified the Lab Administrator to verify your activation.
-- Antigravity Institutional AI Support"""

        t2 = HelpdeskTicket(
            ticket_number="HD-2026-00102",
            raised_by_id=student_objs[1].user_id,
            category="academic",
            priority="medium",
            status="open",
            title="Request for MATLAB & JetBrains license key for AI Lab project",
            description="Our team requires MATLAB Computer Vision toolbox and PyCharm Professional license for our semester 5 project.",
            resolution=ai_reply_2,
        )
        db.session.add_all([t1, t2])
        db.session.flush()

        # Add comment to t1
        c1 = TicketComment(
            ticket_id=t1.id,
            author_id=sysadmin_user.id,
            body="Confirmed issue resolved after AP channel recalibration. Closing ticket.",
            is_internal=False,
        )
        c_ai = TicketComment(
            ticket_id=t1.id,
            author_id=sysadmin_user.id,
            body=ai_reply_1,
            is_internal=False,
        )
        db.session.add_all([c1, c_ai])

        print("[*] Seeding Library Books, Copies & Circulation...")
        book1 = LibraryBook(
            title="Computer Networking: A Top-Down Approach",
            isbn="978-0133594140",
            author="James F. Kurose, Keith W. Ross",
            publisher="Pearson",
            edition="7th",
            department_id=dept_objs["CSE"].id,
            subject_classification="Computer Networks",
            total_copies=5,
            available_copies=4,
        )
        book2 = LibraryBook(
            title="Database System Concepts",
            isbn="978-0078022159",
            author="Abraham Silberschatz, Henry F. Korth",
            publisher="McGraw-Hill",
            edition="7th",
            department_id=dept_objs["CSE"].id,
            subject_classification="Database Systems",
            total_copies=6,
            available_copies=5,
        )
        db.session.add_all([book1, book2])
        db.session.flush()

        copy1 = LibraryCopy(book_id=book1.id, accession_number="ACC-CS-00101", barcode="BC9780133594140-1", is_available=False)
        copy2 = LibraryCopy(book_id=book1.id, accession_number="ACC-CS-00102", barcode="BC9780133594140-2", is_available=True)
        db.session.add_all([copy1, copy2])
        db.session.flush()

        lt = LibraryTransaction(
            book_id=book1.id,
            copy_id=copy1.id,
            student_id=student_objs[0].id,
            member_type="student",
            issue_date=date.today() - timedelta(days=5),
            due_date=date.today() + timedelta(days=9),
            status="issued",
        )
        db.session.add(lt)

        print("[*] Seeding Campus Announcements...")
        a1 = Announcement(
            title="Odd Semester 2026 Examination Schedule Released",
            body="The examination timetable for 3rd, 5th, and 7th semesters has been published. Hall tickets will be downloadable from 25th Nov onwards. Ensure no fee dues are pending.",
            audience="all",
            is_published=True,
            published_by_id=admin_user.id,
        )
        a2 = Announcement(
            title="High-Speed Wi-Fi Upgrade in Aryabhata Hostel",
            body="New dual-band Wi-Fi 6 access points have been provisioned across Aryabhata Hostel wings A and B. Access policy is active from 06:00 to 22:00 daily.",
            audience="students",
            is_published=True,
            published_by_id=sysadmin_user.id,
        )
        db.session.add_all([a1, a2])

        db.session.commit()
        print("[+] SUCCESS: Master seed completed successfully! 100% of institutional modules populated.")


if __name__ == "__main__":
    run_seed()
