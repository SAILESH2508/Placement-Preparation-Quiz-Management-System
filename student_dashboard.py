import random
import time
from datetime import datetime
from utils import (
    print_header, print_sub_header, print_success, print_error, print_warning, print_info,
    get_choice_input, get_valid_input, validate_phone, PRIMARY, SECONDARY, SUCCESS, ERROR, RESET, print_menu
)
from aptitude import AptitudePractice
from coding import CodingQuestions
from quiz import QuizManager
from mock_test import MockTest
from progress import ProgressTracker
from score import ScoreManager
from leaderboard import Leaderboard
from timer import timed_input

class StudentDashboard:
    def __init__(self, db_manager, auth_manager):
        self.db = db_manager
        self.auth = auth_manager
        self.score_manager = ScoreManager(db_manager)

    def start_dashboard(self, student):
        """Displays main dashboard loop for logged-in students."""
        student_id = student["id"]
        
        while True:
            # Re-fetch student details in case they were updated in profile edit
            curr = self.db.query("SELECT * FROM students WHERE id = ?", (student_id,), fetchone=True)
            if not curr:
                print_error("Error reloading student session.")
                break

            student_name = curr["name"]
            
            print_menu(f"STUDENT DASHBOARD - Welcome, {student_name}!", [
                "Aptitude Practice",
                "Coding Questions",
                "Technical Quiz Test",
                "Mock Placement Test",
                "Progress Tracker & Badges",
                "View History & Scores",
                "Global Leaderboard",
                "My Profile Section",
                "Daily Challenge Question",
                "Logout"
            ])

            choice = get_choice_input("Select Option", list(range(1, 11)))
            
            if choice == "10":
                print_info("Logging out from student session...")
                break
            elif choice == "1":
                apt = AptitudePractice(self.db, self.score_manager)
                apt.start_practice(student_id)
            elif choice == "2":
                cod = CodingQuestions(self.db)
                cod.start_coding(student_id)
            elif choice == "3":
                qz = QuizManager(self.db, self.score_manager)
                qz.start_quiz(student_id)
            elif choice == "4":
                mt = MockTest(self.db, self.score_manager)
                mt.start_mock_test(student_id)
            elif choice == "5":
                pt = ProgressTracker(self.db)
                pt.display_student_progress(student_id)
                input("\nPress Enter to return...")
            elif choice == "6":
                self.score_manager.view_scores(student_id)
                input("\nPress Enter to return...")
            elif choice == "7":
                lb = Leaderboard(self.db)
                lb.display_leaderboard(student_id)
                input("\nPress Enter to return...")
            elif choice == "8":
                self._manage_profile(student_id)
            elif choice == "9":
                self._run_daily_challenge(student_id)

    def _manage_profile(self, student_id):
        """Displays user profile details and supports updates."""
        while True:
            student = self.db.query("SELECT * FROM students WHERE id = ?", (student_id,), fetchone=True)
            if not student:
                break
                
            print_header("MY PROFILE SECTION")
            print(f"{PRIMARY}Name         :{RESET} {student['name']}")
            print(f"{PRIMARY}Register Num :{RESET} {student['register_number']}")
            print(f"{PRIMARY}Department   :{RESET} {student['department']}")
            print(f"{PRIMARY}Email        :{RESET} {student['email']}")
            print(f"{PRIMARY}Phone Number :{RESET} {student['phone']}")
            print(f"{SECONDARY}{'-'*40}{RESET}")
            print_menu("Profile Settings Options", [
                "Edit Profile Details (Name, Phone)",
                "Change Password",
                "Go Back"
            ])

            choice = get_choice_input("Select Option", [1, 2, 3])
            
            if choice == "3":
                break
            elif choice == "2":
                self.auth.change_password(student_id)
                input("\nPress Enter to continue...")
            elif choice == "1":
                print_sub_header("Edit Profile details")
                new_name = input(f"Enter Name [{student['name']}]: ").strip() or student['name']
                
                # Validation loop for phone
                while True:
                    phone_input = input(f"Enter Phone [{student['phone']}]: ").strip()
                    if not phone_input:
                        new_phone = student['phone']
                        break
                    elif validate_phone(phone_input):
                        new_phone = phone_input
                        break
                    else:
                        print_error("Invalid phone number. Must be 10 digits.")

                self.db.query(
                    "UPDATE students SET name = ?, phone = ? WHERE id = ?",
                    (new_name, new_phone, student_id),
                    commit=True
                )
                print_success("Profile details updated successfully!")
                input("\nPress Enter to continue...")

    def _run_daily_challenge(self, student_id):
        """Presents a deterministic daily challenge question."""
        print_header("DAILY CHALLENGE QUESTION")

        today_str = datetime.now().strftime("%Y-%m-%d")
        challenge_test_type = f"Daily Challenge: {today_str}"

        # 1. Check if already attempted today
        chk = self.db.query(
            "SELECT score FROM scores WHERE student_id = ? AND test_type = ?",
            (student_id, challenge_test_type),
            fetchone=True
        )

        if chk:
            if chk['score'] > 0:
                print_success("You have already completed today's challenge! Come back tomorrow.")
            else:
                print_error("You attempted today's challenge but got it incorrect. Better luck tomorrow!")
            input("\nPress Enter to return...")
            return

        # 2. Select a deterministic question using today's date as random seed
        seed_val = int(datetime.now().strftime("%Y%m%d"))
        
        # We draw from quiz_questions table
        all_qs = self.db.query("SELECT * FROM quiz_questions", fetchall=True)
        if not all_qs:
            print_warning("No questions available for daily challenge. Check back later.")
            input("\nPress Enter to return...")
            return

        # Deterministically seed random number generator
        rng = random.Random(seed_val)
        q = rng.choice(all_qs)

        # 3. Present the question
        print_info("Each student gets 1 attempt per day. Correct answer unlocks the Daily badge!")
        print(f"\n{PRIMARY}Question:{RESET}\n{q['question']}\n")
        
        options = {
            "A": q["option1"],
            "B": q["option2"],
            "C": q["option3"],
            "D": q["option4"]
        }
        for k, v in options.items():
            print(f" {PRIMARY}{k}.{RESET} {v}")

        # Timer limit 60 seconds
        print(f"\n{SECONDARY}You have 60 seconds to answer.{RESET}")
        is_correct = False
        user_ans = "UNANSWERED"

        try:
            ans_raw = timed_input("\nEnter Answer (A/B/C/D): ", 60)
            user_ans = ans_raw.strip().upper()
            selected_text = options.get(user_ans, "Invalid")
            
            if selected_text.strip().lower() == q["correct_answer"].strip().lower():
                print_success("CONGRATULATIONS! CORRECT ANSWER!")
                is_correct = True
            else:
                print_error("INCORRECT ANSWER.")
        except TimeoutError:
            print_error("\nTime expired!")

        # 4. Save Score
        score_val = 1 if is_correct else 0
        self.score_manager.add_score(
            student_id=student_id,
            test_type=challenge_test_type,
            score=score_val,
            max_score=1,
            details=f"Daily challenge date: {today_str} | Answered: {user_ans}"
        )

        if not is_correct:
            print_info(f"\nCorrect Answer was: {q['correct_answer']}")

        input("\nPress Enter to return...")
