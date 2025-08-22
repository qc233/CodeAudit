from datetime import datetime

from app import db


class Result:
    def __init__(self, code=None, msg=None, data=None):
        self.code = code
        self.msg = msg
        self.data = data

    @classmethod
    def success(cls, data):
        return cls(0, 'OK', data).to_dict()

    @classmethod
    def fail(cls, msg):
        return cls(1, msg, None).to_dict()

    def to_dict(self):
        return {'code': self.code, 'msg': self.msg, 'data': self.data}


class AuditRecord(db.Model):
    __tablename__ = 'audit_record'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.Text, nullable=False)
    result = db.Column(db.Text, nullable=False)
    model_name = db.Column(db.String(64), nullable=False)
    record_time = db.Column(db.DateTime, nullable=False, default=datetime.now)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    cost_time = db.Column(db.Integer, nullable=False, default=0)
    token = db.Column(db.Integer, nullable=False)
    rate = db.Column(db.Integer, nullable=False, default=5)

    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'result': self.result,
            'model_name': self.model_name,
            'record_time': self.record_time,
            'user_id': self.user_id,
            'cost_time': self.cost_time,
            'token': self.token,
            'rate': self.rate/2
        }