from utils import (
    print_success, print_error, print_warning, print_info, 
    get_valid_input, validate_email, validate_phone, validate_password
)

class AuthManager:
    def __init__(self, db_manager):
        self.db = db_manager

    def register(self):
        """Registers a new student after validating inputs."""
        print("\n=== STUDENT REGISTRATION ===")
        
        name = get_valid_input("Enter Full Name: ")

        # Verify unique register number
        def reg_chk(r):
            res = self.db.query("SELECT id FROM students WHERE register_number = ?", (r,), fetchone=True)
            return res is None

        register_number = get_valid_input(
            "Enter Register Number: ", 
            validator_fn=reg_chk, 
            error_msg="Register number already registered."
        )

        department = get_valid_input("Enter Department (e.g. CSE, ECE): ")
        
        # Verify unique email
        def email_chk(e):
            if not validate_email(e):
                return False
            # Check db
            res = self.db.query("SELECT id FROM students WHERE email = ?", (e,), fetchone=True)
            return res is None

        email = get_valid_input(
            "Enter Email Address: ", 
            validator_fn=email_chk, 
            error_msg="Invalid email or email already registered."
        )

        phone = get_valid_input(
            "Enter Phone Number (10 digits): ", 
            validator_fn=validate_phone, 
            error_msg="Must be exactly 10 digits."
        )

        password = get_valid_input(
            "Enter Password: ", 
            validator_fn=validate_password, 
            error_msg="Weak password",
            secure=True
        )

        confirm_password = get_valid_input(
            "Confirm Password: ", 
            validator_fn=lambda p: p == password, 
            error_msg="Passwords do not match.",
            secure=True
        )

        # Insert student
        sql = "INSERT INTO students (name, register_number, email, phone, password, department) VALUES (?, ?, ?, ?, ?, ?)"
        self.db.query(sql, (name, register_number, email, phone, password, department), commit=True)

        # Get the new student's ID
        student_row = self.db.query("SELECT id FROM students WHERE email = ?", (email,), fetchone=True)
        if student_row:
            student_id = student_row['id']
            # Seed progress record for the student
            self.db.query(
                "INSERT OR IGNORE INTO progress (student_id, completed_quizzes, completed_mock_tests, average_score, strong_area, weak_area) VALUES (?, 0, 0, 0.0, 'None', 'None')",
                (student_id,), 
                commit=True
            )
            # Seed leaderboard record
            self.db.query(
                "INSERT OR IGNORE INTO leaderboard (student_id, highest_score, rank) VALUES (?, 0.0, 999)",
                (student_id,),
                commit=True
            )

        print_success("Registration successful! You can now log in.")
        return True

    def login(self):
        """Logs in a student and returns student data if successful."""
        print("\n=== STUDENT LOGIN ===")
        email = get_valid_input("Enter Registered Email: ")
        password = get_valid_input("Enter Password: ", secure=True)

        sql = "SELECT id, name, register_number, email, phone, department FROM students WHERE email = ? AND password = ?"
        student = self.db.query(sql, (email, password), fetchone=True)

        if student:
            print_success(f"Welcome back, {student['name']}!")
            return {
                "id": student["id"],
                "name": student["name"],
                "register_number": student["register_number"],
                "email": student["email"],
                "phone": student["phone"],
                "department": student["department"]
            }
        else:
            print_error("Invalid email or password.")
            return None

    def forgot_password(self):
        """Resets the password if email and phone numbers match."""
        print("\n=== FORGOT PASSWORD ===")
        email = get_valid_input("Enter Registered Email: ")
        phone = get_valid_input("Enter Registered Phone Number: ")

        sql = "SELECT id FROM students WHERE email = ? AND phone = ?"
        student = self.db.query(sql, (email, phone), fetchone=True)

        if student:
            print_info("Identity verified successfully.")
            new_password = get_valid_input(
                "Enter New Password: ", 
                validator_fn=validate_password, 
                error_msg="Weak password",
                secure=True
            )
            confirm_password = get_valid_input(
                "Confirm New Password: ", 
                validator_fn=lambda p: p == new_password, 
                error_msg="Passwords do not match.",
                secure=True
            )

            update_sql = "UPDATE students SET password = ? WHERE id = ?"
            self.db.query(update_sql, (new_password, student["id"]), commit=True)
            print_success("Password updated successfully! Please log in.")
            return True
        else:
            print_error("No student record found matching that email and phone number.")
            return False

    def change_password(self, student_id):
        """Changes the password for an already logged-in student."""
        print("\n=== CHANGE PASSWORD ===")
        current_password = get_valid_input("Enter Current Password: ", secure=True)

        # Verify old password
        chk = self.db.query("SELECT password FROM students WHERE id = ?", (student_id,), fetchone=True)
        if not chk or chk['password'] != current_password:
            print_error("Incorrect current password. Action cancelled.")
            return False

        new_password = get_valid_input(
            "Enter New Password: ", 
            validator_fn=validate_password, 
            error_msg="Weak password",
            secure=True
        )
        confirm_password = get_valid_input(
            "Confirm New Password: ", 
            validator_fn=lambda p: p == new_password, 
            error_msg="Passwords do not match.",
            secure=True
        )

        self.db.query("UPDATE students SET password = ? WHERE id = ?", (new_password, student_id), commit=True)
        print_success("Password changed successfully!")
        return True
