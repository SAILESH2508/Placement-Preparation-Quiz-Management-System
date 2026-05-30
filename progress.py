from utils import print_header, print_sub_header, print_info, print_error, PRIMARY, SECONDARY, SUCCESS, ERROR, RESET, BG_GREEN

class ProgressTracker:
    def __init__(self, db_manager):
        self.db = db_manager

    def display_student_progress(self, student_id):
        """Displays a comprehensive progress report for a student."""
        # 1. Fetch student info
        student = self.db.query("SELECT name, email, phone FROM students WHERE id = ?", (student_id,), fetchone=True)
        if not student:
            print_error("Student not found.")
            return

        # 2. Sync progress table first
        # We trigger a recalculation to make sure database is up to date
        from score import ScoreManager
        sm = ScoreManager(self.db)
        sm._recalculate_progress(student_id)

        # 3. Read progress summary
        progress = self.db.query("SELECT * FROM progress WHERE student_id = ?", (student_id,), fetchone=True)
        
        print_header(f"Progress Report: {student['name']}")
        print(f"{PRIMARY}Email:{RESET} {student['email']}")
        print(f"{PRIMARY}Phone:{RESET} {student['phone']}")
        print(f"{SECONDARY}{'-'*40}{RESET}")

        if progress:
            avg = progress['average_score'] if progress['average_score'] is not None else 0.0
            print(f"{PRIMARY}Quizzes Completed:{RESET} {progress['completed_quizzes']}")
            print(f"{PRIMARY}Mock Tests Taken:{RESET} {progress['completed_mock_tests']}")
            print(f"{PRIMARY}Overall Avg Score:{RESET} {avg:.1f}%")
            print(f"{PRIMARY}Strongest Area:{RESET} {progress['strong_area']}")
            print(f"{PRIMARY}Weakest Area:{RESET} {progress['weak_area']}")
        else:
            print(f"{PRIMARY}Quizzes Completed:{RESET} 0")
            print(f"{PRIMARY}Mock Tests Taken:{RESET} 0")
            print(f"{PRIMARY}Overall Avg Score:{RESET} 0.0%")
            print(f"{PRIMARY}Strongest Area:{RESET} None")
            print(f"{PRIMARY}Weakest Area:{RESET} None")

        # 4. Display Coding Topics Progress
        self._display_coding_progress(student_id)

        # 5. Display Badges Earned
        self._display_badges(student_id)

    def _display_coding_progress(self, student_id):
        """Calculates and renders completion bars for all 8 coding categories."""
        print_sub_header("Coding Topics Completion")

        # Total categories available
        categories = ["Arrays", "Strings", "Searching", "Sorting", "Recursion", "Linked List", "Stack & Queue", "Dynamic Programming"]
        
        # Get count of total questions in DB per category
        total_sql = "SELECT category, COUNT(*) as cnt FROM coding_questions GROUP BY category"
        total_rows = self.db.query(total_sql, fetchall=True)
        total_dict = {r['category']: r['cnt'] for r in total_rows} if total_rows else {}

        # Get count of completed questions per category for this student
        comp_sql = """
        SELECT q.category, COUNT(*) as cnt 
        FROM completed_coding c
        JOIN coding_questions q ON c.question_id = q.id
        WHERE c.student_id = ?
        GROUP BY q.category
        """
        comp_rows = self.db.query(comp_sql, (student_id,), fetchall=True)
        comp_dict = {r['category']: r['cnt'] for r in comp_rows} if comp_rows else {}

        for cat in categories:
            total_cnt = total_dict.get(cat, 0)
            completed_cnt = comp_dict.get(cat, 0)
            
            # Calculate percentage
            pct = int((completed_cnt / total_cnt) * 100) if total_cnt > 0 else 0
            
            # Render a mini ASCII progress bar (10 blocks)
            blocks = pct // 10
            bar = "█" * blocks + "░" * (10 - blocks)
            
            print(f"{cat:<20} : {pct:>3}% [{bar}] ({completed_cnt}/{total_cnt} solved)")

    def _display_badges(self, student_id):
        """Diagnoses and prints earned badges for the student."""
        print_sub_header("My Achievement Badges")

        badges = []

        # 1. Profile Starter
        badges.append({
            "name": "Profile Starter",
            "desc": "Successfully registered and set up a student account.",
            "earned": True
        })

        # 2. Aptitude Cadet (Completed at least 3 aptitude practice questions)
        apt_count_row = self.db.query(
            "SELECT COUNT(*) as cnt FROM scores WHERE student_id = ? AND test_type LIKE 'Aptitude Practice%'",
            (student_id,), fetchone=True
        )
        apt_count = apt_count_row['cnt'] if apt_count_row else 0
        badges.append({
            "name": "Aptitude Cadet",
            "desc": "Practiced 3 or more Aptitude questions.",
            "earned": apt_count >= 3
        })

        # 3. Code Warrior (Completed first coding question)
        code_count_row = self.db.query(
            "SELECT COUNT(*) as cnt FROM completed_coding WHERE student_id = ?",
            (student_id,), fetchone=True
        )
        code_count = code_count_row['cnt'] if code_count_row else 0
        badges.append({
            "name": "Code Warrior",
            "desc": "Solved and verified your first coding question.",
            "earned": code_count >= 1
        })

        # 4. Mock Conqueror (Passed mock test with >= 75%)
        mock_high_row = self.db.query(
            "SELECT MAX(percentage) as high FROM scores WHERE student_id = ? AND test_type = 'Mock Placement Test'",
            (student_id,), fetchone=True
        )
        mock_high = mock_high_row['high'] if mock_high_row and mock_high_row['high'] is not None else 0.0
        badges.append({
            "name": "Mock Conqueror",
            "desc": "Passed a full Mock Placement Test with 75% or higher.",
            "earned": mock_high >= 75.0
        })

        # 5. Daily Disciplined (Attempted Daily challenge)
        daily_count_row = self.db.query(
            "SELECT COUNT(*) as cnt FROM scores WHERE student_id = ? AND test_type LIKE 'Daily Challenge%'",
            (student_id,), fetchone=True
        )
        daily_count = daily_count_row['cnt'] if daily_count_row else 0
        badges.append({
            "name": "Daily Disciplined",
            "desc": "Successfully completed a Daily Challenge question.",
            "earned": daily_count >= 1
        })

        # 6. Perfect Scorer (Scored 100% on any quiz)
        quiz_perfect_row = self.db.query(
            "SELECT COUNT(*) as cnt FROM scores WHERE student_id = ? AND percentage = 100.0 AND test_type LIKE 'Quiz%'",
            (student_id,), fetchone=True
        )
        perfect_count = quiz_perfect_row['cnt'] if quiz_perfect_row else 0
        badges.append({
            "name": "Perfect Scorer",
            "desc": "Scored 100% on any Technical Quiz.",
            "earned": perfect_count >= 1
        })

        # Render badges
        earned_any = False
        for badge in badges:
            if badge["earned"]:
                earned_any = True
                print(f"{BG_GREEN} [★] {badge['name']} {RESET} - {SUCCESS}{badge['desc']}{RESET}")
            else:
                print(f"{RESET} [ ] {SECONDARY}{badge['name']} (Locked) - {badge['desc']}{RESET}")
                
        if not earned_any:
            print_info("No badges earned yet. Keep practicing to unlock rewards!")
        print()
