from app import db


class Service(db.Model):
    __tablename__ = 'Service'

    serviceID = db.Column(db.Integer,     primary_key=True, autoincrement=True)
    name      = db.Column(db.String(100), nullable=False)
    price     = db.Column(db.Float,       nullable=False)
    duration  = db.Column(db.Integer,     nullable=False)
    isActive  = db.Column(db.Boolean,     default=True, nullable=False)

    def __init__(self, service_name: str, price: float,
                 duration: int, isActive: bool = True):
        self.name     = service_name
        self.price    = price
        self.duration = duration
        self.isActive = isActive

    # Setters
    @property
    def price_val(self):
        return self.price

    @price_val.setter
    def price_val(self, value: float):
        if value >= 0:
            self.price = value
        else:
            raise ValueError('Price cannot be negative')

    @property
    def duration_val(self):
        return self.duration

    @duration_val.setter
    def duration_val(self, value: int):
        if value > 0:
            self.duration = value
        else:
            raise ValueError('Duration must be greater than zero')

    #methods
    def get_details(self) -> dict:
        """Returns service fields as a dictionary."""
        return {
            'serviceID': self.serviceID,
            'name'     : self.name,
            'price'    : self.price,
            'duration' : self.duration,
            'isActive' : self.isActive
        }

    def update(self, new_name: str = None,
               new_price: float = None,
               new_duration: int = None):
        """Updates provided fields and commits to database."""
        if not self.isActive:
            raise ValueError('Cannot update an inactive service')
        if new_name is not None:
            self.name = new_name
        if new_price is not None:
            self.price_val = new_price
        if new_duration is not None:
            self.duration_val = new_duration
        db.session.commit()

    def deactivate(self):
        """Soft-deletes the service."""
        if not self.isActive:
            raise ValueError('Service is already inactive')
        self.isActive = False
        db.session.commit()
