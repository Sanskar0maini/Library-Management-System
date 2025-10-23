from flask_sqlalchemy import SQLAlchemy
from datetime import date
from flask_login import UserMixin
db=SQLAlchemy()

class managers(db.Model,UserMixin):
    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(100),nullable=False)
    password=db.Column(db.String(100),nullable=False)
    role=db.Column(db.String(100),nullable=False)
    toshowname=db.Column(db.String(100),nullable=False)

class Users(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(100),nullable=False)
    email=db.Column(db.String(100),nullable=False)
    contact=db.Column(db.String(100),nullable=False)

class Libraryitems(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(100),nullable=False)
    author=db.Column(db.String(100),nullable=True)
    genre=db.Column(db.String(100),nullable=True)
    edition=db.Column(db.String(100),nullable=True)
    date=db.Column(db.Date,nullable=True)
    category=db.Column(db.String(100),nullable=False)
    available=db.Column(db.Integer,nullable=False)
    issued=db.Column(db.Integer,default=0,nullable=False)

class Genre(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(100),nullable=False)


class BorrowedResults(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    item_type=db.Column(db.String(100),nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey('libraryitems.id'))
    issue_date=db.Column(db.Date,default=date.today,nullable=False)
    tentative_date=db.Column(db.Date,nullable=True)
    return_date=db.Column(db.Date,nullable=True)
    issue_status=db.Column(db.String(100),nullable=False)
    return_status=db.Column(db.String(100),nullable=False)
    group_id = db.Column(db.String(100), nullable=True)

    user = db.relationship('Users', backref='borrowed_results')
    item = db.relationship("Libraryitems", backref="borrowed_results")

