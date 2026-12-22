from datetime import date
from marshmallow import Schema, fields, validate, validates, ValidationError

class Applicationschema(Schema):                                    
    company = fields.Str(required=True)                             # company is a must, and must be text
    role = fields.Str(required=True, validate=validate.Length(min=1, max=100))  # role: 1 to 100 letters
    status = fields.Str()                                           # optional; the service sets the default
    notes = fields.Str(allow_none=True)                             # optional; can also be null
    applied_date = fields.Date()                                    # optional; format 2026-12-20

    @validates("company")                                           # check for the company field
    def validate_company(self, value, **kwargs):                    # value = what the user sent
        # strip() removes spaces, so "   " also counts as empty
        if not value.strip():                                       # is it empty after removing spaces?
            raise ValidationError("Company must not be empty.")     # send this message if empty

    @validates("applied_date")                                      # check for the date field
    def validate_applied_date(self, value, **kwargs):               # value = the date the user sent
        if value > date.today():                                    # is it after today?
            raise ValidationError("Applied date cannot be in the future.")  # send this message if yes
class Registerschema(Schema):                      # checks the data for creating an account
    email = fields.Email(required=True, validate=validate.Length(max=120))   # must look like an email, and fit the column
    password = fields.Str(required=True, validate=validate.Length(min=8, max=128))   # at least 8; the upper limit stops huge inputs

class Loginschema(Schema):                         # checks the data for logging in
    email = fields.Email(required=True)            # must look like an email
    password = fields.Str(required=True)           # no length rule here, so the policy isn't revealed to attackers       