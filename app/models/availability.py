from app import db


class Availability(db.Model):
    __tablename__ = 'Availability'

    availID   = db.Column(db.Integer, primary_key=True, autoincrement=True)
    date      = db.Column(db.Date,    nullable=False)
    startTime = db.Column(db.Time,    nullable=False)
    endTime   = db.Column(db.Time,    nullable=False)
    isBlocked = db.Column(db.Boolean, default=False, nullable=False)
    reason    = db.Column(db.String(255), default='')

    def __init__(self, avail_date, startTime, endTime,
                 isBlocked: bool = False, reason: str = ''):
        self.date      = avail_date
        self.startTime = startTime
        self.endTime   = endTime
        self.isBlocked = isBlocked
        self.reason    = reason

    # Methods
    def block(self, reason: str = 'Blocked by administrator'):
        """Marks this slot as blocked"""
        if self.isBlocked:
            raise ValueError('This time slot is already blocked')
        self.isBlocked = True
        self.reason    = reason
        db.session.commit()

    def unblock(self):
        """Removes the block."""
        if not self.isBlocked:
            raise ValueError('This time slot is not currently blocked')
        self.isBlocked = False
        self.reason    = ''
        db.session.commit()

    def is_available(self) -> bool:
        """Returns True if the slot is not blocked."""
        return not self.isBlocked
