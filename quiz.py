import time
from utils import (
    print_header, print_sub_header, print_success, print_error, print_warning, print_info,
    get_choice_input, PRIMARY, SECONDARY, SUCCESS, ERROR, RESET, print_menu
)
from timer import timed_input

class QuizManager:
    def __init__(self, db_manager, score_manager):
        self.db = db_manager
        self.score_manager = score_manager

    def start_quiz(self, student_id):
        """Starts a multiple-choice technical quiz with overall timer control."""
        print_menu("Select Quiz Difficulty", [
            "Easy   (5 questions, 2 mins timer)",
            "Medium (5 questions, 3 mins timer)",
            "Hard   (5 questions, 4 mins timer)",
            "Go Back"
        ])
        
        diff_choice = get_choice_input("Select Option", [1, 2, 3, 4])
        if diff_choice == "4":
            return

        diff_map = {
            "1": ("Easy", 120),  # 2 mins
            "2": ("Medium", 180), # 3 mins
            "3": ("Hard", 240)    # 4 mins
        }
        difficulty, time_limit = diff_map[diff_choice]

        # Fetch questions
        sql = "SELECT * FROM quiz_questions WHERE difficulty = ? ORDER BY RANDOM() LIMIT 5"
        questions = self.db.query(sql, (difficulty,), fetchall=True)

        if not questions:
            print_warning("No quiz questions available for this difficulty yet.")
            input("\nPress Enter to return...")
            return

        # Setup session variables
        start_time = time.time()
        answers = {} # question_id -> user_choice
        timed_out = False

        print_info(f"Quiz started! You have {time_limit // 60} minutes to complete the quiz.")
        print_info("Press Enter after typing your option (A/B/C/D) for each question.")
        input("Press Enter to begin the quiz...")

        for idx, q in enumerate(questions, 1):
            # Calculate remaining time
            elapsed = time.time() - start_time
            remaining = time_limit - elapsed

            if remaining <= 0:
                print_error("\nTime limit reached! Auto-submitting the quiz...")
                timed_out = True
                break

            print_header(f"Question {idx} of {len(questions)} [Time Left: {int(remaining)}s]")
            print(f"\n{PRIMARY}Question:{RESET}\n{q['question']}\n")
            
            options = {
                "A": q["option1"],
                "B": q["option2"],
                "C": q["option3"],
                "D": q["option4"]
            }
            for k, v in options.items():
                print(f" {PRIMARY}{k}.{RESET} {v}")

            # Timed input for this question
            try:
                prompt = f"\n{SECONDARY}Enter Answer (A/B/C/D): {RESET}"
                ans_raw = timed_input(prompt, remaining)
                ans = ans_raw.strip().upper()
                if ans in ["A", "B", "C", "D"]:
                    answers[q['id']] = ans
                else:
                    answers[q['id']] = "INVALID"
            except TimeoutError:
                print_error("\nTime limit reached! Auto-submitting the quiz...")
                timed_out = True
                break

        # Calculate scores
        total_marks = 0
        obtained_marks = 0
        correct_count = 0

        # We will build a review list
        review = []

        for q in questions:
            q_id = q['id']
            marks = q['marks']
            total_marks += marks
            
            user_ans = answers.get(q_id, "UNANSWERED")
            options = {
                "A": q["option1"],
                "B": q["option2"],
                "C": q["option3"],
                "D": q["option4"]
            }
            
            # Map choice to option text
            user_text = options.get(user_ans, "No Answer")
            correct_text = q['correct_answer']

            is_correct = (user_text.strip().lower() == correct_text.strip().lower())
            
            if is_correct:
                obtained_marks += marks
                correct_count += 1

            review.append({
                "question": q['question'],
                "user_ans": user_ans,
                "user_text": user_text,
                "correct_text": correct_text,
                "is_correct": is_correct,
                "marks": marks
            })

        percentage = (obtained_marks / total_marks) * 100 if total_marks > 0 else 0.0
        passed = percentage >= 60.0
        status_text = f"{SUCCESS}PASS{RESET}" if passed else f"{ERROR}FAIL{RESET}"

        # Print Scorecard
        print_header("Quiz Scorecard")
        print(f"{PRIMARY}Difficulty:{RESET} {difficulty}")
        print(f"{PRIMARY}Total Questions:{RESET} {len(questions)}")
        print(f"{PRIMARY}Correct Answers:{RESET} {correct_count} / {len(questions)}")
        print(f"{PRIMARY}Total Marks Secured:{RESET} {obtained_marks} / {total_marks}")
        print(f"{PRIMARY}Percentage:{RESET} {percentage:.1f}%")
        print(f"{PRIMARY}Result Status:{RESET} {status_text}")
        print(f"{SECONDARY}{'-'*40}{RESET}")

        # Print detailed question review
        print_sub_header("Question Review")
        for idx, item in enumerate(review, 1):
            marker = f"{SUCCESS}[✓]{RESET}" if item['is_correct'] else f"{ERROR}[✗]{RESET}"
            print(f"\n{idx}. {marker} {item['question']}")
            print(f"   Your Answer   : {item['user_ans']} ({item['user_text']})")
            print(f"   Correct Answer: {item['correct_text']}")
            print(f"   Marks Allocated: {item['marks']}")

        # Save to DB
        self.score_manager.add_score(
            student_id=student_id,
            test_type=f"Quiz Test: {difficulty}",
            score=obtained_marks,
            max_score=total_marks,
            details=f"Correct: {correct_count}/{len(questions)}"
        )

        input("\nPress Enter to return to menu...")
