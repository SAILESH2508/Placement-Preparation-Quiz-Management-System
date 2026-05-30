import random
from utils import (
    print_header, print_success, print_error, print_warning, print_info,
    get_choice_input, PRIMARY, SECONDARY, SUCCESS, ERROR, RESET, print_menu
)
from timer import timed_input

class AptitudePractice:
    def __init__(self, db_manager, score_manager):
        self.db = db_manager
        self.score_manager = score_manager

    def start_practice(self, student_id):
        """Main flow for Aptitude practice sessions."""
        while True:
            print_menu("Aptitude Practice Module", [
                "Quantitative Aptitude",
                "Logical Reasoning",
                "Verbal Ability",
                "Go Back"
            ])
            
            cat_choice = get_choice_input("Select Category", [1, 2, 3, 4])
            if cat_choice == "4":
                break

            category_map = {
                "1": "Quantitative Aptitude",
                "2": "Logical Reasoning",
                "3": "Verbal Ability"
            }
            category = category_map[cat_choice]

            print_menu(f"Select Difficulty - {category}", [
                "Easy   (30 seconds)",
                "Medium (60 seconds)",
                "Hard   (90 seconds)",
                "Go Back"
            ])
            
            diff_choice = get_choice_input("Select Difficulty", [1, 2, 3, 4])
            if diff_choice == "4":
                continue

            diff_map = {
                "1": ("Easy", 30),
                "2": ("Medium", 60),
                "3": ("Hard", 90)
            }
            difficulty, timer_sec = diff_map[diff_choice]

            # Fetch a random question matching criteria
            sql = """
            SELECT * FROM aptitude_questions 
            WHERE category = ? AND difficulty = ? 
            ORDER BY RANDOM() LIMIT 1
            """
            q = self.db.query(sql, (category, difficulty), fetchone=True)
            
            if not q:
                print_warning("No questions available in this category/difficulty combination yet.")
                input("\nPress Enter to return...")
                continue

            self._run_question_session(student_id, q, timer_sec)
            input("\nPress Enter to continue...")

    def _run_question_session(self, student_id, q, timer_sec):
        """Presents a question, triggers timed input, and stores scores."""
        print_header(f"Practice: {q['category']} ({q['difficulty']})")
        print(f"\n{PRIMARY}Question:{RESET}\n{q['question']}\n")
        
        # Display options
        options = {
            "A": q["option1"],
            "B": q["option2"],
            "C": q["option3"],
            "D": q["option4"]
        }
        for key, val in options.items():
            print(f" {PRIMARY}{key}.{RESET} {val}")
        print(f"\n{SECONDARY}You have {timer_sec} seconds to answer.{RESET}")

        user_ans = None
        is_correct = False
        timed_out = False

        # Prompt user using timed input helper
        prompt = f"\n{SECONDARY}Enter your choice (A/B/C/D): {RESET}"
        try:
            ans_raw = timed_input(prompt, timer_sec)
            user_ans = ans_raw.strip().upper()
        except TimeoutError:
            timed_out = True
            print_error("Time limit exceeded!")

        if not timed_out:
            if user_ans not in ["A", "B", "C", "D"]:
                print_error("Invalid option typed! Counted as incorrect.")
                is_correct = False
            else:
                selected_text = options[user_ans]
                if selected_text.strip().lower() == q["correct_answer"].strip().lower():
                    print_success("CORRECT ANSWER!")
                    is_correct = True
                else:
                    print_error("INCORRECT ANSWER.")
                    is_correct = False
        else:
            is_correct = False

        # Show explanation
        print(f"\n{PRIMARY}Correct Answer:{RESET} {q['correct_answer']}")
        print(f"{PRIMARY}Explanation:{RESET}\n{q['explanation']}")

        # Save Score
        score_val = 1 if is_correct else 0
        self.score_manager.add_score(
            student_id=student_id,
            test_type=f"Aptitude Practice: {q['category']}",
            score=score_val,
            max_score=1,
            details=f"Question ID: {q['id']} | Answered: {user_ans if user_ans else 'Timeout'}"
        )
