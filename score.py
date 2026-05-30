from datetime import datetime
from utils import print_header, print_info, print_success, print_error, PRIMARY, SECONDARY, SUCCESS, ERROR, RESET

class ScoreManager:
    def __init__(self, db_manager):
        self.db = db = db_manager

    def add_score(self, student_id, test_type, score, max_score, details=None):
        """Calculates percentage and inserts a score record into the database."""
        percentage = (score / max_score) * 100 if max_score > 0 else 0.0
        percentage = round(percentage, 2)
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        sql = """
        INSERT INTO scores (student_id, test_type, score, percentage, date, details)
        VALUES (?, ?, ?, ?, ?, ?)
        """
        self.db.query(sql, (student_id, test_type, score, percentage, date_str, details), commit=True)
        
        # Check and update leaderboard highest score if applicable
        self._update_leaderboard(student_id)
        
        # Recalculate progress stats
        self._recalculate_progress(student_id)
        
        return percentage

    def view_scores(self, student_id):
        """Displays all past test score histories."""
        print_header("My Attempt History")
        
        sql = "SELECT test_type, score, percentage, date FROM scores WHERE student_id = ? ORDER BY date DESC"
        rows = self.db.query(sql, (student_id,), fetchall=True)

        if not rows:
            print_info("No test attempts recorded yet. Start practicing to see your scores!")
            return

        # Render Table
        print(f"{PRIMARY}{'Test Type':<25} {'Score':<8} {'Percentage':<12} {'Date/Time':<20} {'Status':<10}{RESET}")
        print(f"{SECONDARY}{'-'*75}{RESET}")
        for r in rows:
            status = f"{SUCCESS}PASS{RESET}" if r['percentage'] >= 60.0 else f"{ERROR}FAIL{RESET}"
            pct_str = f"{r['percentage']:.1f}%"
            score_str = f"{r['score']}"
            print(f"{r['test_type']:<25} {score_str:<8} {pct_str:<12} {r['date']:<20} {status:<10}")

        self.print_ascii_trend(student_id)

    def print_ascii_trend(self, student_id):
        """Renders an ASCII bar chart of the last 10 test percentages."""
        sql = "SELECT test_type, percentage, date FROM scores WHERE student_id = ? ORDER BY date ASC LIMIT 10"
        rows = self.db.query(sql, (student_id,), fetchall=True)
        if not rows:
            return

        print_header("Performance Trend (Last 10 Tests)")
        print(f"{SECONDARY}Each block represents 5%:{RESET}\n")

        for idx, r in enumerate(rows, 1):
            pct = int(r['percentage'])
            blocks = pct // 5
            bar = "█" * blocks + "░" * (20 - blocks)
            # Shorten test type to prevent alignment issues
            test_name = r['test_type']
            if len(test_name) > 18:
                test_name = test_name[:15] + "..."
            
            color = SUCCESS if pct >= 60 else ERROR
            print(f"{SECONDARY}#{idx:<2} {test_name:<18} : {RESET}{color}{pct:>3}% {RESET}[{color}{bar}{RESET}]")
        print()

    def _update_leaderboard(self, student_id):
        """Updates highest score in leaderboard if student just set a new high."""
        # Find highest score in mock tests or quizzes
        sql_high = "SELECT MAX(percentage) as high FROM scores WHERE student_id = ?"
        res = self.db.query(sql_high, (student_id,), fetchone=True)
        
        if res and res['high'] is not None:
            highest = res['high']
            # Update leaderboard
            sql_upd = """
            INSERT INTO leaderboard (student_id, highest_score)
            VALUES (?, ?)
            ON CONFLICT(student_id) DO UPDATE SET highest_score = MAX(highest_score, excluded.highest_score)
            """
            self.db.query(sql_upd, (student_id, highest), commit=True)

    def _recalculate_progress(self, student_id):
        """Updates progress stats for the student in progress table."""
        # Count quizzes
        sql_quizzes = "SELECT COUNT(*) as cnt, AVG(percentage) as avg_pct FROM scores WHERE student_id = ? AND test_type LIKE 'Quiz%'"
        quiz_res = self.db.query(sql_quizzes, (student_id,), fetchone=True)
        completed_quizzes = quiz_res['cnt'] if quiz_res else 0
        
        # Count mock tests
        sql_mocks = "SELECT COUNT(*) as cnt FROM scores WHERE student_id = ? AND test_type = 'Mock Placement Test'"
        mock_res = self.db.query(sql_mocks, (student_id,), fetchone=True)
        completed_mocks = mock_res['cnt'] if mock_res else 0

        # Average score
        sql_avg = "SELECT AVG(percentage) as overall_avg FROM scores WHERE student_id = ?"
        avg_res = self.db.query(sql_avg, (student_id,), fetchone=True)
        avg_score = avg_res['overall_avg'] if avg_res and avg_res['overall_avg'] is not None else 0.0

        # Identify strong/weak areas based on aptitude categories or overall test performance
        # We can query category-based scores
        sql_cat_scores = """
        SELECT test_type, AVG(percentage) as cat_avg 
        FROM scores 
        WHERE student_id = ? AND test_type LIKE 'Aptitude%'
        GROUP BY test_type
        """
        cat_rows = self.db.query(sql_cat_scores, (student_id,), fetchall=True)
        
        strong = "None"
        weak = "None"
        if cat_rows:
            # Sort categories by average score
            sorted_cats = sorted(cat_rows, key=lambda x: x['cat_avg'])
            weak = sorted_cats[0]['test_type'].replace("Aptitude Practice: ", "")
            strong = sorted_cats[-1]['test_type'].replace("Aptitude Practice: ", "")

        # Save to progress table
        sql_prog = """
        INSERT INTO progress (student_id, completed_quizzes, completed_mock_tests, average_score, strong_area, weak_area)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(student_id) DO UPDATE SET
            completed_quizzes = excluded.completed_quizzes,
            completed_mock_tests = excluded.completed_mock_tests,
            average_score = excluded.average_score,
            strong_area = excluded.strong_area,
            weak_area = excluded.weak_area
        """
        self.db.query(sql_prog, (student_id, completed_quizzes, completed_mocks, avg_score, strong, weak), commit=True)
