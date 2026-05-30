import os
import sys
import subprocess
from datetime import datetime
from utils import (
    print_header, print_success, print_error, print_warning, print_info,
    get_choice_input, get_valid_input, PRIMARY, SECONDARY, SUCCESS, ERROR, RESET, print_menu
)

class CodingQuestions:
    def __init__(self, db_manager):
        self.db = db_manager

    def start_coding(self, student_id):
        """Main flow for selecting coding categories and solving questions."""
        while True:
            categories = [
                "Arrays", "Strings", "Searching", "Sorting", 
                "Recursion", "Linked List", "Stack & Queue", "Dynamic Programming"
            ]
            menu_items = list(categories) + ["Go Back"]
            print_menu("Coding Questions Module", menu_items)

            choice = get_choice_input("Select Category", list(range(1, len(categories)+2)))
            if choice == str(len(categories)+1):
                break

            category = categories[int(choice) - 1]
            self._list_questions(student_id, category)

    def _list_questions(self, student_id, category):
        """Lists all questions under the chosen category and indicates completed ones."""
        while True:
            # Fetch questions and check if completed
            sql = """
            SELECT q.id, q.difficulty, q.question, 
                   (SELECT 1 FROM completed_coding c WHERE c.student_id = ? AND c.question_id = q.id) as is_completed
            FROM coding_questions q
            WHERE q.category = ?
            """
            questions = self.db.query(sql, (student_id, category), fetchall=True)

            if not questions:
                print_info("No questions in this category yet. Admin will add them soon!")
                input("\nPress Enter to return...")
                break

            menu_items = []
            for q in questions:
                status = "[Solved]" if q['is_completed'] else "[Unsolved]"
                snippet = q['question'][:50] + "..." if len(q['question']) > 50 else q['question']
                menu_items.append(f"{status} ({q['difficulty']}) - {snippet}")
            menu_items.append("Go Back")
            
            print_menu(f"Category: {category}", menu_items)

            q_choice = get_choice_input("Select Question to View", list(range(1, len(questions)+2)))
            if q_choice == str(len(questions)+1):
                break

            selected_q = questions[int(q_choice) - 1]
            # Fetch full question details
            full_q = self.db.query("SELECT * FROM coding_questions WHERE id = ?", (selected_q['id'],), fetchone=True)
            self._solve_question_menu(student_id, full_q)

    def _solve_question_menu(self, student_id, q):
        """Displays full problem statement and offers options to run/mark completed."""
        while True:
            print_header(f"Problem: {q['category']} - {q['difficulty']}")
            print(f"\n{PRIMARY}Problem Description:{RESET}\n{q['question']}\n")
            print(f"{PRIMARY}Constraints:{RESET}\n{q['constraints']}\n")
            print(f"{PRIMARY}Sample Input:{RESET}\n{q['sample_input']}\n")
            print(f"{PRIMARY}Sample Output:{RESET}\n{q['sample_output']}\n")
            
            # Check completion status
            chk = self.db.query(
                "SELECT date_completed FROM completed_coding WHERE student_id = ? AND question_id = ?",
                (student_id, q['id']), fetchone=True
            )
            
            if chk:
                print_success(f"You solved this question on: {chk['date_completed']}")
                
            print_menu("Options", [
                "Submit Python Code (Run & Verify)",
                "Mark as Completed Manually",
                "View Explanation / Solution hint",
                "Go Back"
            ])

            choice = get_choice_input("Select Option", [1, 2, 3, 4])
            if choice == "4":
                break
            elif choice == "1":
                self._submit_code_flow(student_id, q)
            elif choice == "2":
                self._mark_completed(student_id, q['id'], code_submitted="// Marked completed manually")
            elif choice == "3":
                print_header("Explanation & Hint")
                print(q['explanation'])
                input("\nPress Enter to continue...")

    def _submit_code_flow(self, student_id, q):
        """Runs student's Python code in a subprocess to verify output."""
        print_menu("Code Submission Screen", [
            "Paste Python code directly in console (type 'END' on a new line when finished)",
            "Provide path to a Python (.py) file on your computer",
            "Go Back"
        ])

        choice = get_choice_input("Select Option", [1, 2, 3])
        code = ""

        if choice == "3":
            return
        elif choice == "1":
            print(f"\n{PRIMARY}Paste/Write your code below. Type 'END' on a new line and press Enter to run:{RESET}\n")
            code_lines = []
            while True:
                line = input()
                if line.strip() == "END":
                    break
                code_lines.append(line)
            code = "\n".join(code_lines)
        elif choice == "2":
            path = get_valid_input("Enter absolute path to Python file: ")
            if not os.path.exists(path):
                print_error("File not found! Please check path.")
                input("\nPress Enter to return...")
                return
            try:
                with open(path, "r", encoding="utf-8") as f:
                    code = f.read()
            except Exception as e:
                print_error(f"Failed to read file: {e}")
                input("\nPress Enter to return...")
                return

        if not code.strip():
            print_warning("No code submitted.")
            input("\nPress Enter to return...")
            return

        # Execute and check
        print_info("Compiling and running against sample test cases...")
        success = self._run_test_case(code, q['sample_input'], q['sample_output'])

        if success:
            print_success("ALL SAMPLE TEST CASES PASSED!")
            self._mark_completed(student_id, q['id'], code)
        else:
            print_error("TEST CASE FAILED.")
            
        input("\nPress Enter to return...")

    def _run_test_case(self, code, sample_input, sample_output):
        """Runs the code in a temp file via subprocess, feed sample_input, compare output."""
        temp_filename = "temp_code_run.py"
        try:
            with open(temp_filename, "w", encoding="utf-8") as f:
                f.write(code)

            # Standard inputs are fed as string
            # We strip trailing/leading spaces to prevent diff mismatches
            proc = subprocess.run(
                [sys.executable, temp_filename],
                input=sample_input,
                capture_output=True,
                text=True,
                timeout=5
            )

            # Clean up temp file
            if os.path.exists(temp_filename):
                os.remove(temp_filename)

            if proc.returncode != 0:
                print_error("Runtime / Compilation Error:")
                print(proc.stderr)
                return False

            received_output = proc.stdout.strip().replace("\r\n", "\n")
            expected_output = sample_output.strip().replace("\r\n", "\n")

            if received_output == expected_output:
                return True
            else:
                print_warning("Output mismatch:")
                print(f"{PRIMARY}Input provided:{RESET}\n{sample_input}")
                print(f"{SUCCESS}Expected Output:{RESET}\n{expected_output}")
                print(f"{ERROR}Received Output:{RESET}\n{received_output}")
                return False

        except subprocess.TimeoutExpired:
            print_error("Execution Timeout! Code took longer than 5 seconds to run (possible infinite loop).")
            if os.path.exists(temp_filename):
                os.remove(temp_filename)
            return False
        except Exception as e:
            print_error(f"System error during code execution: {e}")
            if os.path.exists(temp_filename):
                os.remove(temp_filename)
            return False

    def _mark_completed(self, student_id, question_id, code_submitted):
        """Marks a coding question as completed in the database."""
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        sql = """
        INSERT INTO completed_coding (student_id, question_id, code_submitted, date_completed)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(student_id, question_id) DO UPDATE SET
            code_submitted = excluded.code_submitted,
            date_completed = excluded.date_completed
        """
        self.db.query(sql, (student_id, question_id, code_submitted, date_str), commit=True)
        
        # Save score attempt as well (100 marks for complete coding task)
        # We can add this to scores to reflect in overall averages
        self.db.query("""
        INSERT INTO scores (student_id, test_type, score, percentage, date, details)
        VALUES (?, ?, 100, 100.0, ?, ?)
        """, (student_id, "Coding Practice", date_str, f"Solved Question ID: {question_id}"), commit=True)
        
        # Recalculate student progress metrics
        from score import ScoreManager
        sm = ScoreManager(self.db)
        sm._recalculate_progress(student_id)
        
        print_success("Coding question marked as completed! Progress saved.")
