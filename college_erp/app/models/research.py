"""Research and development models."""
from app.extensions import db
from app.models.base import BaseModel


class ResearchProject(BaseModel):
    __tablename__ = "research_projects"

    title = db.Column(db.String(255), nullable=False)
    principal_investigator_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    funding_agency = db.Column(db.String(180))
    grant_amount = db.Column(db.Numeric(14, 2), default=0)
    sanctioned_date = db.Column(db.Date)
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    status = db.Column(db.String(20), default="proposed")  # proposed/ongoing/completed
    progress_percent = db.Column(db.Integer, default=0)
    expenditure = db.Column(db.Numeric(14, 2), default=0)
    ethics_approval = db.Column(db.Boolean, default=False)

    principal_investigator = db.relationship("Employee")


class ResearchProposal(BaseModel):
    __tablename__ = "research_proposals"

    title = db.Column(db.String(255), nullable=False)
    submitted_by_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    funding_agency = db.Column(db.String(180))
    requested_amount = db.Column(db.Numeric(14, 2), default=0)
    submitted_date = db.Column(db.Date)
    status = db.Column(db.String(20), default="submitted")  # submitted/under_review/approved/rejected


class Publication(BaseModel):
    __tablename__ = "publications"

    title = db.Column(db.String(255), nullable=False)
    author_ids = db.Column(db.String(255))
    journal_name = db.Column(db.String(255))
    publication_type = db.Column(db.String(40), default="journal")  # journal/conference/patent/copyright/book
    issn_isbn = db.Column(db.String(40))
    volume = db.Column(db.String(20))
    publication_year = db.Column(db.Integer)
    indexing = db.Column(db.String(60))  # scopus/wos/ugc_care/sci
    doi = db.Column(db.String(120))
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    file_path = db.Column(db.String(255))


class Patent(BaseModel):
    __tablename__ = "patents"

    title = db.Column(db.String(255), nullable=False)
    inventors = db.Column(db.String(255))
    application_number = db.Column(db.String(60))
    filing_date = db.Column(db.Date)
    grant_date = db.Column(db.Date)
    status = db.Column(db.String(30), default="filed")  # filed/published/granted
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
