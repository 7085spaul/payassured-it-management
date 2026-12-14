import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Literal, get_args

AssetCategory = Literal['Laptop','Desktop','Mobile Phone','Monitor','Networking Equipment','Accessories','Other']
AssetStatus = Literal['Available','Assigned','Under Maintenance','Retired']
SubscriptionCategory = Literal['Productivity Software','Cloud Infrastructure','Artificial Intelligence','Developer Tools','Security','Domain and Hosting','Communication','Other']
SubscriptionStatus = Literal['Active','Expired','Cancelled']
BillingCycle = Literal['Monthly','Quarterly','Half-Yearly','Yearly']
EmploymentStatus = Literal['Active','Inactive']


class ValidationError(ValueError):
    def __init__(self, field, message):
        self.field = field
        super().__init__(message)


def validate_field(field, kind, value):
    choices = get_args(kind)
    if choices:
        if value not in choices:
            raise ValidationError(field, 'Choose one of: ' + ', '.join(choices) + '.')
        return value
    if kind == 'date':
        try:
            return value if type(value) is date else date.fromisoformat(value)
        except (TypeError, ValueError):
            raise ValidationError(field, 'Enter a valid ISO date.') from None
    if kind == 'money':
        try:
            amount = Decimal(str(value))
            if not amount.is_finite() or not 0 < amount <= Decimal('999999999999.99'):
                raise InvalidOperation
            if amount != amount.quantize(Decimal('.01')):
                raise InvalidOperation
            return amount
        except (InvalidOperation, ValueError):
            raise ValidationError(field, 'Enter a positive INR amount with up to two decimal places.') from None
    if kind in ('positive', 'count'):
        minimum = int(kind == 'positive')
        if type(value) is not int or not minimum <= value <= 2147483647:
            raise ValidationError(field, f'Enter a whole number between {minimum} and 2147483647.')
        return value
    if kind == 'bool':
        if type(value) is not bool:
            raise ValidationError(field, 'Enter true or false.')
        return value
    if kind == 'email':
        if not isinstance(value, str) or len(value.strip()) > 254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value.strip()):
            raise ValidationError(field, 'Enter a valid email address.')
        return value.strip().lower()
    if not isinstance(value, str) or not (0 if field == 'notes' else 1) <= len(value.strip()) <= kind:
        raise ValidationError(field, f'Enter text of up to {kind} characters.')
    return value.strip()


class Input:
    model_fields = {}
    defaults = {}

    def __init__(self, values):
        self.values = values

    @classmethod
    def model_validate(cls, values):
        for field in values.keys() - cls.model_fields.keys():
            raise ValidationError(field, 'Unknown field.')
        cleaned = {}
        for field, kind in cls.model_fields.items():
            if field not in values and field not in cls.defaults:
                raise ValidationError(field, 'This field is required.')
            cleaned[field] = validate_field(field, kind, values.get(field, cls.defaults.get(field)))
        cls.check(cleaned)
        return cls(cleaned)

    @staticmethod
    def check(values):
        pass

    def model_dump(self, include=None):
        return self.values if include is None else {key: value for key, value in self.values.items() if key in include}


class Employee(Input):
    model_fields = dict(employee_id=80, employee_name=200, email='email', department=120, employment_status=EmploymentStatus)
    defaults = {'employment_status': 'Active'}


class AssetCreate(Input):
    model_fields = dict(asset_code=80, asset_name=200, asset_category=AssetCategory, brand=120, model=120,
                        serial_number=120, purchase_date='date', purchase_price='money', warranty_expiry_date='date', notes=5000)
    defaults = {'notes': ''}

    @staticmethod
    def check(values):
        if values['warranty_expiry_date'] < values['purchase_date']:
            raise ValidationError('warranty_expiry_date', 'Warranty expiry must be on or after purchase date.')


class Asset(AssetCreate):
    model_fields = {**AssetCreate.model_fields, 'asset_status': AssetStatus}
    defaults = {**AssetCreate.defaults, 'asset_status': 'Available'}


class Subscription(Input):
    model_fields = dict(subscription_name=200, service_provider=120, subscription_category=SubscriptionCategory,
                        subscription_cost='money', billing_cycle=BillingCycle, subscription_start_date='date',
                        next_renewal_date='date', total_licenses='positive', used_licenses='count',
                        subscription_status=SubscriptionStatus, auto_renewal='bool', notes=5000)
    defaults = dict(subscription_status='Active', auto_renewal=False, notes='')

    @staticmethod
    def check(values):
        if values['used_licenses'] > values['total_licenses']:
            raise ValidationError('used_licenses', 'Used licenses cannot exceed purchased licenses.')
        if values['next_renewal_date'] < values['subscription_start_date']:
            raise ValidationError('next_renewal_date', 'Renewal date must be on or after start date.')


class Assignment(Input):
    model_fields = {'employee_id': 'positive'}

