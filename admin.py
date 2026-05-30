import os
import csv
from utils import (
    print_header, print_sub_header, print_success, print_error, print_warning, print_info,
    get_choice_input, get_valid_input, PRIMARY, SECONDARY, SUCCESS, ERROR, RESET, MUTED, print_menu
)
from leaderboard import Leaderboard

class AdminPanel:
    def __init__(self, db_manager):
        self.db = db_manager

    def login(self):
        """Authenticates admin credentials against admin database table."""
        print_header("Admin Panel Login")
        username = get_valid_input("Enter Admin Username: ")
        password = get_valid_input("Enter Admin Password: ", secure=True)

        sql = "SELECT * FROM admin WHERE username = ? AND password = ?"
        res = self.db.query(sql, (username, password), fetchone=True)
        
        if res:
            print_success("Admin logged in successfully!")
            return True
        else:
            print_error("Invalid administrative credentials.")
            return False

    def start_panel(self):
        """Displays main loop for administrator tasks."""
        while True:
            print_menu("ADMINISTRATIVE DASHBOARD", [
                "Add Aptitude Question",
                "Add Coding Question",
                "Add Quiz MCQ Question",
                "Edit Question Details",
                "Delete Question",
                "View Student Progress & Stats",
                "View Global Leaderboard",
                "View All Students Score History",
                "Generate & Export Performance Reports",
                "Log Out"
            ])

            choice = get_choice_input("Select Action", list(range(1, 11)))
            if choice == "10":
                print_info("Logging out from Administrative Panel...")
                break
            elif choice == "1":
                self._add_aptitude_question()
            elif choice == "2":
                self._add_coding_question()
            elif choice == "3":
                self._add_quiz_question()
            elif choice == "4":
                self._edit_question_menu()
            elif choice == "5":
                self._delete_question_menu()
            elif choice == "6":
                self._view_student_progress()
            elif choice == "7":
                lb = Leaderboard(self.db)
                lb.display_leaderboard()
                input("\nPress Enter to continue...")
            elif choice == "8":
                self._view_all_scores()
            elif choice == "9":
                self._generate_reports()

    # CRUD: Add Question Functions
    def _add_aptitude_question(self):
        print_header("Add Aptitude Question")
        cat = get_choice_input("Select Category", ["Quantitative Aptitude", "Logical Reasoning", "Verbal Ability"])
        diff = get_choice_input("Select Difficulty", ["Easy", "Medium", "Hard"])
        question = get_valid_input("Enter Question Statement: ")
        opt1 = get_valid_input("Enter Option A: ")
        opt2 = get_valid_input("Enter Option B: ")
        opt3 = get_valid_input("Enter Option C: ")
        opt4 = get_valid_input("Enter Option D: ")
        
        correct = get_choice_input("Select Correct Option Text", [opt1, opt2, opt3, opt4])
        explanation = get_valid_input("Enter Answer Explanation: ")

        sql = """
        INSERT INTO aptitude_questions (category, difficulty, question, option1, option2, option3, option4, correct_answer, explanation)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        self.db.query(sql, (cat, diff, question, opt1, opt2, opt3, opt4, correct, explanation), commit=True)
        print_success("Aptitude question added successfully!")

    def _add_coding_question(self):
        print_header("Add Coding Question")
        categories = ["Arrays", "Strings", "Searching", "Sorting", "Recursion", "Linked List", "Stack & Queue", "Dynamic Programming"]
        cat = get_choice_input("Select Category", categories)
        diff = get_choice_input("Select Difficulty", ["Easy", "Medium", "Hard"])
        question = get_valid_input("Enter Problem Description: ")
        sample_in = get_valid_input("Enter Sample Input (standard lines format): ")
        sample_out = get_valid_input("Enter Sample Output: ")
        constraints = get_valid_input("Enter Problem Constraints: ")
        explanation = get_valid_input("Enter Brief Explanation/Hint: ")

        sql = """
        INSERT INTO coding_questions (category, difficulty, question, sample_input, sample_output, constraints, explanation)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        self.db.query(sql, (cat, diff, question, sample_in, sample_out, constraints, explanation), commit=True)
        print_success("Coding question added successfully!")

    def _add_quiz_question(self):
        print_header("Add Quiz Question")
        diff = get_choice_input("Select Difficulty", ["Easy", "Medium", "Hard"])
        question = get_valid_input("Enter MCQ Question: ")
        opt1 = get_valid_input("Enter Option A: ")
        opt2 = get_valid_input("Enter Option B: ")
        opt3 = get_valid_input("Enter Option C: ")
        opt4 = get_valid_input("Enter Option D: ")
        
        correct = get_choice_input("Select Correct Option Text", [opt1, opt2, opt3, opt4])
        
        marks_map = {"Easy": 1, "Medium": 2, "Hard": 3}
        marks = marks_map[diff]

        sql = """
        INSERT INTO quiz_questions (difficulty, question, option1, option2, option3, option4, correct_answer, marks)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        self.db.query(sql, (diff, question, opt1, opt2, opt3, opt4, correct, marks), commit=True)
        print_success(f"Quiz question added successfully (Allocated: {marks} marks)!")

    # CRUD: Edit Question Functions
    def _edit_question_menu(self):
        print_menu("Edit Question Details", [
            "Aptitude Practice Questions",
            "Coding Practice Questions",
            "Technical Quiz Questions",
            "Go Back"
        ])

        choice = get_choice_input("Select option", [1, 2, 3, 4])
        if choice == "4":
            return
        
        q_id = get_valid_input("Enter Question ID to Edit: ", validator_fn=lambda x: x.isdigit(), error_msg="Must be a number.")
        q_id = int(q_id)

        if choice == "1":
            # Edit Aptitude
            q = self.db.query("SELECT * FROM aptitude_questions WHERE id = ?", (q_id,), fetchone=True)
            if not q:
                print_error(f"Aptitude question ID {q_id} not found.")
                return
            print_sub_header("Editing Aptitude Question")
            print(f"{MUTED}Press Enter to keep current values unchanged.{RESET}\n")

            cat = input(f"Category [{q['category']}]: ").strip() or q['category']
            diff = input(f"Difficulty [{q['difficulty']}]: ").strip() or q['difficulty']
            question = input(f"Question Statement [{q['question']}]: ").strip() or q['question']
            opt1 = input(f"Option A [{q['option1']}]: ").strip() or q['option1']
            opt2 = input(f"Option B [{q['option2']}]: ").strip() or q['option2']
            opt3 = input(f"Option C [{q['option3']}]: ").strip() or q['option3']
            opt4 = input(f"Option D [{q['option4']}]: ").strip() or q['option4']
            correct = input(f"Correct Answer [{q['correct_answer']}]: ").strip() or q['correct_answer']
            explanation = input(f"Explanation [{q['explanation']}]: ").strip() or q['explanation']

            sql = """
            UPDATE aptitude_questions 
            SET category=?, difficulty=?, question=?, option1=?, option2=?, option3=?, option4=?, correct_answer=?, explanation=?
            WHERE id=?
            """
            self.db.query(sql, (cat, diff, question, opt1, opt2, opt3, opt4, correct, explanation, q_id), commit=True)
            print_success("Aptitude question updated successfully!")

        elif choice == "2":
            # Edit Coding
            q = self.db.query("SELECT * FROM coding_questions WHERE id = ?", (q_id,), fetchone=True)
            if not q:
                print_error(f"Coding question ID {q_id} not found.")
                return
            print_sub_header("Editing Coding Question")
            print(f"{MUTED}Press Enter to keep current values unchanged.{RESET}\n")

            cat = input(f"Category [{q['category']}]: ").strip() or q['category']
            diff = input(f"Difficulty [{q['difficulty']}]: ").strip() or q['difficulty']
            question = input(f"Question/Problem Description [{q['question']}]: ").strip() or q['question']
            sample_in = input(f"Sample Input [{q['sample_input']}]: ").strip() or q['sample_input']
            sample_out = input(f"Sample Output [{q['sample_output']}]: ").strip() or q['sample_output']
            constraints = input(f"Constraints [{q['constraints']}]: ").strip() or q['constraints']
            explanation = input(f"Explanation [{q['explanation']}]: ").strip() or q['explanation']

            sql = """
            UPDATE coding_questions 
            SET category=?, difficulty=?, question=?, sample_input=?, sample_output=?, constraints=?, explanation=?
            WHERE id=?
            """
            self.db.query(sql, (cat, diff, question, sample_in, sample_out, constraints, explanation, q_id), commit=True)
            print_success("Coding question updated successfully!")

        elif choice == "3":
            # Edit Quiz
            q = self.db.query("SELECT * FROM quiz_questions WHERE id = ?", (q_id,), fetchone=True)
            if not q:
                print_error(f"Quiz question ID {q_id} not found.")
                return
            print_sub_header("Editing Quiz MCQ Question")
            print(f"{MUTED}Press Enter to keep current values unchanged.{RESET}\n")

            diff = input(f"Difficulty [{q['difficulty']}]: ").strip() or q['difficulty']
            question = input(f"Question [{q['question']}]: ").strip() or q['question']
            opt1 = input(f"Option A [{q['option1']}]: ").strip() or q['option1']
            opt2 = input(f"Option B [{q['option2']}]: ").strip() or q['option2']
            opt3 = input(f"Option C [{q['option3']}]: ").strip() or q['option3']
            opt4 = input(f"Option D [{q['option4']}]: ").strip() or q['option4']
            correct = input(f"Correct Answer [{q['correct_answer']}]: ").strip() or q['correct_answer']
            
            marks_map = {"Easy": 1, "Medium": 2, "Hard": 3}
            marks = marks_map.get(diff, q['marks'])

            sql = """
            UPDATE quiz_questions 
            SET difficulty=?, question=?, option1=?, option2=?, option3=?, option4=?, correct_answer=?, marks=?
            WHERE id=?
            """
            self.db.query(sql, (diff, question, opt1, opt2, opt3, opt4, correct, marks, q_id), commit=True)
            print_success("Quiz question updated successfully!")

    # CRUD: Delete Question Functions
    def _delete_question_menu(self):
        print_menu("Delete Question Menu", [
            "Aptitude Practice Questions",
            "Coding Practice Questions",
            "Technical Quiz Questions",
            "Go Back"
        ])

        choice = get_choice_input("Select option", [1, 2, 3, 4])
        if choice == "4":
            return

        q_id = get_valid_input("Enter Question ID to Delete: ", validator_fn=lambda x: x.isdigit(), error_msg="Must be a number.")
        q_id = int(q_id)

        # Retrieve confirm
        confirm = get_choice_input("Are you sure you want to delete this question? (Y/N)", ["Y", "N", "y", "n"])
        if confirm.upper() == "N":
            print_info("Delete operation cancelled.")
            return

        if choice == "1":
            self.db.query("DELETE FROM aptitude_questions WHERE id = ?", (q_id,), commit=True)
            print_success(f"Aptitude Question {q_id} deleted successfully.")
        elif choice == "2":
            self.db.query("DELETE FROM coding_questions WHERE id = ?", (q_id,), commit=True)
            print_success(f"Coding Question {q_id} deleted successfully.")
        elif choice == "3":
            self.db.query("DELETE FROM quiz_questions WHERE id = ?", (q_id,), commit=True)
            print_success(f"Quiz Question {q_id} deleted successfully.")

    # Student Stats Viewer
    def _view_student_progress(self):
        print_header("Student Progress Explorer")
        students = self.db.query("SELECT id, name, register_number, department, email FROM students", fetchall=True)
        
        if not students:
            print_info("No students registered yet.")
            input("\nPress Enter to return...")
            return

        # List all students
        print(f"{PRIMARY}{'ID':<6} {'Register Num':<15} {'Dept':<8} {'Student Name':<25} {'Email Address':<25}{RESET}")
        print(f"{SECONDARY}{'-'*85}{RESET}")
        for s in students:
            print(f"{s['id']:<6} {s['register_number']:<15} {s['department']:<8} {s['name']:<25} {s['email']:<25}")
        
        student_id_str = get_valid_input("\nEnter Student ID to check progress details: ")
        
        # Verify student id
        sid = int(student_id_str) if student_id_str.isdigit() else 0
        chk = self.db.query("SELECT name FROM students WHERE id = ?", (sid,), fetchone=True)
        if not chk:
            print_error("Invalid student ID.")
            input("\nPress Enter to return...")
            return

        # Fetch progress details
        from progress import ProgressTracker
        pt = ProgressTracker(self.db)
        pt.display_student_progress(sid)
        input("\nPress Enter to return...")

    # View Score histories
    def _view_all_scores(self):
        print_header("Global Attempt Scores Log")
        sql = """
        SELECT s.name, s.email, sc.test_type, sc.score, sc.percentage, sc.date 
        FROM scores sc
        JOIN students s ON sc.student_id = s.id
        ORDER BY sc.date DESC
        """
        rows = self.db.query(sql, fetchall=True)

        if not rows:
            print_info("No student scores registered yet.")
            input("\nPress Enter to return...")
            return

        # Print Score Table
        print(f"{PRIMARY}{'Student Name':<20} {'Test Type':<25} {'Score':<8} {'%':<8} {'Date/Time':<20}{RESET}")
        print(f"{SECONDARY}{'-'*85}{RESET}")
        for r in rows:
            print(f"{r['name']:<20} {r['test_type']:<25} {r['score']:<8} {r['percentage']:>5.1f}%  {r['date']:<20}")
        
        input("\nPress Enter to return...")

    # File Exporting Module
    def _generate_reports(self):
        print_header("Performance Report Generator")
        print_info("Building performance reports and exporting to CSV files...")
        
        # Create reports/ directory if not exists
        os.makedirs("reports", exist_ok=True)

        # 1. Export Student Performance Report
        try:
            student_file = "reports/student_performance_report.csv"
            students_data = self.db.query("""
                SELECT s.id, s.name, s.register_number, s.department, s.email, s.phone,
                       p.completed_quizzes, p.completed_mock_tests, p.average_score, p.strong_area, p.weak_area
                FROM students s
                LEFT JOIN progress p ON s.id = p.student_id
            """, fetchall=True)
            
            with open(student_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Student ID", "Name", "Register Number", "Department", "Email", "Phone", "Completed Quizzes", "Completed Mock Tests", "Average Score %", "Strong Area", "Weak Area"])
                if students_data:
                    for row in students_data:
                        avg_sc = f"{row['average_score']:.2f}" if row['average_score'] is not None else "0.00"
                        writer.writerow([
                            row['id'], row['name'], row['register_number'], row['department'], row['email'], row['phone'],
                            row['completed_quizzes'] or 0, row['completed_mock_tests'] or 0,
                            avg_sc, row['strong_area'] or 'None', row['weak_area'] or 'None'
                        ])
            print_success(f"Generated: {student_file}")
        except Exception as e:
            print_error(f"Failed to generate Student Performance Report: {e}")

        # 2. Export Score Attempt History
        try:
            score_file = "reports/score_history_report.csv"
            scores_data = self.db.query("""
                SELECT sc.id, s.name, s.email, sc.test_type, sc.score, sc.percentage, sc.date, sc.details
                FROM scores sc
                JOIN students s ON sc.student_id = s.id
                ORDER BY sc.date DESC
            """, fetchall=True)

            with open(score_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Attempt ID", "Student Name", "Email", "Test Type", "Score", "Percentage %", "Date Attempted", "Details"])
                if scores_data:
                    for row in scores_data:
                        writer.writerow([
                            row['id'], row['name'], row['email'], row['test_type'],
                            row['score'], f"{row['percentage']:.2f}", row['date'], row['details'] or ''
                        ])
            print_success(f"Generated: {score_file}")
        except Exception as e:
            print_error(f"Failed to generate Score History Report: {e}")

        # 3. Export Question Pool Inventory
        try:
            q_file = "reports/question_inventory_report.csv"
            
            with open(q_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                
                # Aptitude questions section
                writer.writerow(["--- APTITUDE QUESTIONS ---"])
                writer.writerow(["ID", "Category", "Difficulty", "Question", "Option A", "Option B", "Option C", "Option D", "Correct Option", "Explanation"])
                apt_rows = self.db.query("SELECT * FROM aptitude_questions", fetchall=True)
                if apt_rows:
                    for r in apt_rows:
                        writer.writerow([r['id'], r['category'], r['difficulty'], r['question'], r['option1'], r['option2'], r['option3'], r['option4'], r['correct_answer'], r['explanation']])
                
                writer.writerow([])
                
                # Quiz questions section
                writer.writerow(["--- TECHNICAL QUIZ QUESTIONS ---"])
                writer.writerow(["ID", "Difficulty", "Question", "Option A", "Option B", "Option C", "Option D", "Correct Option", "Marks"])
                quiz_rows = self.db.query("SELECT * FROM quiz_questions", fetchall=True)
                if quiz_rows:
                    for r in quiz_rows:
                        writer.writerow([r['id'], r['difficulty'], r['question'], r['option1'], r['option2'], r['option3'], r['option4'], r['correct_answer'], r['marks']])

                writer.writerow([])

                # Coding questions section
                writer.writerow(["--- CODING CHALLENGE QUESTIONS ---"])
                writer.writerow(["ID", "Category", "Difficulty", "Question", "Sample Input", "Sample Output", "Constraints"])
                code_rows = self.db.query("SELECT * FROM coding_questions", fetchall=True)
                if code_rows:
                    for r in code_rows:
                        writer.writerow([r['id'], r['category'], r['difficulty'], r['question'], r['sample_input'], r['sample_output'], r['constraints']])

            print_success(f"Generated: {q_file}")
        except Exception as e:
            print_error(f"Failed to generate Question Inventory Report: {e}")

        print_info("All reports saved successfully inside the 'reports/' folder!")
        input("\nPress Enter to return...")
