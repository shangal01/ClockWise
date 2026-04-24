from app import db


class CustomerPreference(db.Model):
    __tablename__ = 'CustomerPreference'

    prefID      = db.Column(db.Integer, primary_key=True, autoincrement=True)
    clientID    = db.Column(db.Integer, db.ForeignKey('Client.clientID'), nullable=False)
    prefService = db.Column(db.Integer, db.ForeignKey('Service.serviceID'), nullable=True)
    prefTime    = db.Column(db.Time,    nullable=True)
    commChannel = db.Column(db.String(50), nullable=False, default='email')

    def __init__(self, clientID: int, prefService: int,
                 prefTime, comm_channel: str):
        self.clientID    = clientID
        self.prefService = prefService
        self.prefTime    = prefTime
        self.commChannel = comm_channel

    # setters
    @property
    def commChannel_val(self):
        return self.commChannel

    @commChannel_val.setter
    def commChannel_val(self, value: str):
        allowed = ['email', 'sms', 'none']
        if value in allowed:
            self.commChannel = value
        else:
            raise ValueError(f'Channel must be one of {allowed}')

    # methods
    def update(self, new_service: int = None,
               new_time=None, new_channel: str = None):
        """Updates provided preference fields and commits to database."""
        if new_service is not None:
            self.prefService = new_service
        if new_time is not None:
            self.prefTime = new_time
        if new_channel is not None:
            self.commChannel_val = new_channel
        db.session.commit()

    def get_preference(self) -> dict:
        """
        Returns preference fields as a dictionary including service name.
        """
        from app.models.service import Service
        svc_name = None
        if self.prefService:
            svc = Service.query.get(self.prefService)
            if svc:
                svc_name = svc.name
        return {
            'clientID'        : self.clientID,
            'prefServiceID'   : self.prefService,
            'prefServiceName' : svc_name,
            'prefTime'        : str(self.prefTime) if self.prefTime else None,
            'commChannel'     : self.commChannel
        }
