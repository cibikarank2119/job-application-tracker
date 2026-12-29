class Applicationnotfound(Exception):  # creating a brandnew "Error Card" named ApplicationNotFound.
    "Raised when an application id doesn't exist."  #custom message

    def __init__(self, application_id):  # Whenever this error happens, you have to tell the card which ID number was missing
        self.application_id = application_id # the error card writes down on itself so, it remembers that number later

        super().__init__(f"Application with id {application_id} not found") # handover your custom error message directly to Python's main.so, system knows what text to display when the error happens
                     #super().__init__ means, runs the setup code of the parent class  
class Duplicateapplication(Exception):
    "Raised when the same company and role already exist."

    def __init__(self, company, role):
        self.company = company
        self.role = role
        super().__init__(f"Application for '{role}' at '{company}' already exists")   # f means formatted string, lets you insert variables like {application_id} directly inside your text.
class Invalidresumefile(Exception):                 # our own error for bad uploads
    "Raised when the resume is missing, not a PDF, or empty."

    def __init__(self, message):                    # the reason is passed in when we raise it
        super().__init__(message)                   # it becomes the error's message

class Duplicateuser(Exception):                     # registering an email that is already taken
     "Raised when an account with this email already exists."

     def __init__(self, email):                      # the email is passed in when we raise it
        super().__init__(f"An account with email '{email}' already exists")


class Invalidcredentials(Exception):             
    "Raised when login fails."
    def __init__(self):
        super().__init__("Email or password is incorrect")   

class Invalidcsvfile(Exception):
    def __init__(self, message):
        super().__init__(message)     