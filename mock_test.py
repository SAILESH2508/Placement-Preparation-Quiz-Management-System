import time
import json
import os
from datetime import datetime
from utils import (
    print_header, print_sub_header, print_success, print_error, print_warning, print_info,
    get_choice_input, get_valid_input, PRIMARY, SECONDARY, SUCCESS, ERROR, RESET, print_menu
)
from timer import timed_input

class MockTest:
    def __init__(self, db_manager, score_manager):
        self.db = db_manager
        self.score_manager = score_manager

    def get_state_file_path(self, student_id):
        """Returns the file path for saving mock test state."""
        return f"mock_state_{student_id}.json"

    def start_mock_test(self, student_id):
        """Initiates a mock test session, checking for a paused state first."""
        state_path = self.get_state_file_path(student_id)
        
        if os.path.exists(state_path):
            print_header("Paused Mock Test Found")
            print_warning("You have an incomplete mock test session saved.")
            choice = get_choice_input("Would you like to resume it?", ["Y", "N", "y", "n"])
            
            if choice.upper() == "Y":
                self._resume_mock_test(student_id)
                return
            else:
                # Delete old session
                try:
                    os.remove(state_path)
                    print_info("Discarded the previous session.")
                except Exception as e:
                    print_error(f"Error removing state file: {e}")

        # Start fresh mock test
        self._start_fresh_test(student_id)

    def _start_fresh_test(self, student_id):
        """Generates fresh questions and begins Section 1."""
        print_header("Mock Placement Test Simulator")
        print_info("This test simulates a real placement round in 3 sections:")
        print("1. Aptitude Round  : 3 MCQs (120 seconds)")
        print("2. Technical Round : 3 MCQs (120 seconds)")
        print("3. Coding Round    : 1 Coding Question (300 seconds / 5 mins)")
        print(f"{SECONDARY}You can pause and save your progress after completing any section.{RESET}")
        input("\nPress Enter to begin Section 1 (Aptitude)...")

        # Fetch questions
        apt_qs = self.db.query("SELECT * FROM aptitude_questions ORDER BY RANDOM() LIMIT 3", fetchall=True)
        quiz_qs = self.db.query("SELECT * FROM quiz_questions ORDER BY RANDOM() LIMIT 3", fetchall=True)
        coding_qs = self.db.query("SELECT * FROM coding_questions ORDER BY RANDOM() LIMIT 1", fetchall=True)

        if not apt_qs or not quiz_qs or not coding_qs:
            print_error("Insufficient questions in the database to generate a Mock Test.")
            input("Press Enter to return...")
            return

        # Prepare state dict
        state = {
            "student_id": student_id,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "current_section": 1, # 1: Aptitude, 2: Quiz, 3: Coding
            "apt_score": 0,
            "quiz_score": 0,
            "coding_score": 0,
            "apt_questions": [dict(q) for q in apt_qs],
            "quiz_questions": [dict(q) for q in quiz_qs],
            "coding_questions": [dict(q) for q in coding_qs]
        }

        self._run_aptitude_section(student_id, state)

    def _run_aptitude_section(self, student_id, state):
        """Executes Section 1: Aptitude Round."""
        print_header("SECTION 1: APTITUDE ROUND (3 Questions)")
        print_info("You have 120 seconds for this entire section.")
        time.sleep(1)

        limit = 120
        start_time = time.time()
        score = 0

        for idx, q in enumerate(state["apt_questions"], 1):
            elapsed = time.time() - start_time
            remaining = limit - elapsed
            if remaining <= 0:
                print_error("\nTime expired for Section 1!")
                break

            print_sub_header(f"Aptitude Q{idx} [Time remaining: {int(remaining)}s]")
            print(f"\n{q['question']}\n")
            options = {"A": q["option1"], "B": q["option2"], "C": q["option3"], "D": q["option4"]}
            for k, v in options.items():
                print(f"  {k}. {v}")

            try:
                ans_raw = timed_input(f"\nEnter Choice (A/B/C/D): ", remaining)
                ans = ans_raw.strip().upper()
                if ans in options and options[ans].strip().lower() == q["correct_answer"].strip().lower():
                    score += 1
            except TimeoutError:
                print_error("\nTime expired for Section 1!")
                break

        state["apt_score"] = score
        state["current_section"] = 2 # Advance to next section

        self._save_or_continue_flow(student_id, state, "Section 1 (Aptitude) Completed!")

    def _run_quiz_section(self, student_id, state):
        """Executes Section 2: Technical Round."""
        print_header("SECTION 2: TECHNICAL ROUND (3 Questions)")
        print_info("You have 120 seconds for this entire section.")
        time.sleep(1)

        limit = 120
        start_time = time.time()
        score = 0

        for idx, q in enumerate(state["quiz_questions"], 1):
            elapsed = time.time() - start_time
            remaining = limit - elapsed
            if remaining <= 0:
                print_error("\nTime expired for Section 2!")
                break

            print_sub_header(f"Technical Q{idx} [Time remaining: {int(remaining)}s]")
            print(f"\n{q['question']}\n")
            options = {"A": q["option1"], "B": q["option2"], "C": q["option3"], "D": q["option4"]}
            for k, v in options.items():
                print(f"  {k}. {v}")

            try:
                ans_raw = timed_input(f"\nEnter Choice (A/B/C/D): ", remaining)
                ans = ans_raw.strip().upper()
                if ans in options and options[ans].strip().lower() == q["correct_answer"].strip().lower():
                    # Quiz questions have marks, let's just award 1 mark per correct answer in Mock Test
                    score += 1
            except TimeoutError:
                print_error("\nTime expired for Section 2!")
                break

        state["quiz_score"] = score
        state["current_section"] = 3 # Advance to Coding

        self._save_or_continue_flow(student_id, state, "Section 2 (Technical Quiz) Completed!")

    def _run_coding_section(self, student_id, state):
        """Executes Section 3: Coding Round."""
        print_header("SECTION 3: CODING ROUND (1 Question)")
        print_info("You have 300 seconds (5 minutes) to solve and submit this coding question.")
        time.sleep(1)

        q = state["coding_questions"][0]
        limit = 300
        start_time = time.time()
        score = 0

        print_sub_header(f"Coding Challenge: {q['category']}")
        print(f"\n{PRIMARY}Problem Description:{RESET}\n{q['question']}\n")
        print(f"{PRIMARY}Constraints:{RESET}\n{q['constraints']}\n")
        print(f"{PRIMARY}Sample Input:{RESET}\n{q['sample_input']}\n")
        print(f"{PRIMARY}Sample Output:{RESET}\n{q['sample_output']}\n")

        print_menu("Coding Round Options", [
            "Submit Python Code (Test & Run)",
            "Mark as Completed Manually",
            "Skip Section (Score: 0)"
        ])

        # Calculate time remaining for decision
        elapsed = time.time() - start_time
        remaining = limit - elapsed
        if remaining <= 0:
            print_error("Time expired before solving!")
        else:
            choice = get_choice_input(f"Select option [Time left: {int(remaining)}s]", [1, 2, 3])
            
            # Recalculate remaining time for execution
            elapsed = time.time() - start_time
            remaining = limit - elapsed
            
            if remaining <= 0:
                print_error("Time expired!")
            elif choice == "2":
                score = 100
                print_success("Marked completed.")
            elif choice == "1":
                # We reuse the subprocess check logic from coding.py
                from coding import CodingQuestions
                runner = CodingQuestions(self.db)
                
                print(f"\n{PRIMARY}Paste Python code below (type 'END' on a new line when finished):{RESET}\n")
                code_lines = []
                while True:
                    line = input()
                    if line.strip() == "END":
                        break
                    code_lines.append(line)
                code = "\n".join(code_lines)

                if code.strip():
                    print_info("Running checks...")
                    # We pass the remaining time to subprocess timeout check
                    passed = runner._run_test_case(code, q['sample_input'], q['sample_output'])
                    if passed:
                        print_success("TEST PASSED! 100 Marks secured.")
                        score = 100
                    else:
                        print_error("TEST FAILED.")
                else:
                    print_warning("Empty code submitted.")

        state["coding_score"] = score
        state["current_section"] = 4 # Complete

        self._complete_mock_test(student_id, state)

    def _save_or_continue_flow(self, student_id, state, completion_msg):
        """Displays choices to proceed or pause test."""
        print_success(f"\n{completion_msg}")
        print_menu("Next Steps", [
            "Continue to Next Section",
            "Pause and Save Test (quit to dashboard)",
            "Exit Mock Test (abandon progress)"
        ])

        choice = get_choice_input("Choose option", [1, 2, 3])
        if choice == "1":
            if state["current_section"] == 2:
                self._run_quiz_section(student_id, state)
            elif state["current_section"] == 3:
                self._run_coding_section(student_id, state)
        elif choice == "2":
            self._save_state(student_id, state)
            print_success("Mock test saved! You can resume from the dashboard next time.")
        else:
            print_warning("Mock test abandoned.")

    def _save_state(self, student_id, state):
        """Saves current state dictionary to a JSON file."""
        state_path = self.get_state_file_path(student_id)
        try:
            with open(state_path, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=4)
        except Exception as e:
            print_error(f"Failed to save state to file: {e}")

    def _resume_mock_test(self, student_id):
        """Loads state dictionary and jumps to the correct section."""
        state_path = self.get_state_file_path(student_id)
        try:
            with open(state_path, "r", encoding="utf-8") as f:
                state = json.load(f)
            
            print_success(f"Resumed session saved on: {state['date']}")
            
            current_sec = state["current_section"]
            if current_sec == 2:
                self._run_quiz_section(student_id, state)
            elif current_sec == 3:
                self._run_coding_section(student_id, state)
            else:
                self._start_fresh_test(student_id)
        except Exception as e:
            print_error(f"Error loading saved state: {e}")
            self._start_fresh_test(student_id)

    def _complete_mock_test(self, student_id, state):
        """Calculates final scores, updates SQLite tables, and cleans up the JSON state file."""
        # Clean up save file
        state_path = self.get_state_file_path(student_id)
        if os.path.exists(state_path):
            try:
                os.remove(state_path)
            except Exception:
                pass

        # Total scores
        # 3 Aptitude questions = 3 marks
        # 3 Quiz questions = 3 marks
        # 1 Coding question = 100 marks
        total_possible = 106
        scored = state["apt_score"] + state["quiz_score"] + state["coding_score"]
        percentage = (scored / total_possible) * 100
        percentage = round(percentage, 2)

        # Print Score Report
        print_header("MOCK PLACEMENT SCORECARD")
        print(f"{PRIMARY}Aptitude Section :{RESET} {state['apt_score']} / 3 correct")
        print(f"{PRIMARY}Technical Section:{RESET} {state['quiz_score']} / 3 correct")
        print(f"{PRIMARY}Coding Round     :{RESET} {state['coding_score']} / 100 marks")
        print(f"{SECONDARY}{'-'*40}{RESET}")
        print(f"{PRIMARY}Total Marks Scored:{RESET} {scored} / {total_possible}")
        
        status_color = SUCCESS if percentage >= 60.0 else ERROR
        status_text = "PASS" if percentage >= 60.0 else "FAIL"
        print(f"{PRIMARY}Percentage Score  :{RESET} {status_color}{percentage:.1f}%{RESET}")
        print(f"{PRIMARY}Placement Status  :{RESET} {status_color}{status_text}{RESET}")
        
        # Display feedback
        print_sub_header("Performance Summary")
        if percentage >= 85:
            print_success("Excellent performance! You are fully placement-ready.")
        elif percentage >= 60:
            print_info("Good job! You passed the simulation, but keep practicing to polish your weak areas.")
        else:
            print_error("Need Improvement. Re-practice Aptitude, Quiz, and Coding categories before the next mock round.")

        # Save to database
        self.score_manager.add_score(
            student_id=student_id,
            test_type="Mock Placement Test",
            score=scored,
            max_score=total_possible,
            details=f"Apt:{state['apt_score']}/3, Quiz:{state['quiz_score']}/3, Code:{state['coding_score']}/100"
        )
        
        # Save to mock_test_results
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.db.query(
            "INSERT INTO mock_test_results (student_id, score, percentage, date) VALUES (?, ?, ?, ?)",
            (student_id, scored, percentage, date_str),
            commit=True
        )

        input("\nPress Enter to return to Dashboard...")
