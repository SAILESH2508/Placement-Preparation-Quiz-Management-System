from utils import print_header, print_info, PRIMARY, SECONDARY, SUCCESS, RESET

class Leaderboard:
    def __init__(self, db_manager):
        self.db = db_manager

    def sync_ranks(self):
        """Recalculates all students' highest scores and updates ranks in the DB."""
        # 1. Fetch highest score for each student from scores table
        sql = """
        SELECT s.id as student_id, MAX(sc.percentage) as max_pct
        FROM students s
        LEFT JOIN scores sc ON s.id = sc.student_id
        GROUP BY s.id
        """
        rows = self.db.query(sql, fetchall=True)
        if not rows:
            return

        # Prepare list for update/insert
        student_scores = []
        for r in rows:
            sid = r['student_id']
            high = r['max_pct'] if r['max_pct'] is not None else 0.0
            student_scores.append((sid, high))

        # Sort descending by highest score
        student_scores.sort(key=lambda x: x[1], reverse=True)

        # Update leaderboard table with scores and dynamic ranks
        conn = self.db.connect()
        cursor = conn.cursor()
        try:
            # Clear leaderboard to rebuild fresh ranks
            cursor.execute("DELETE FROM leaderboard")
            
            rank = 1
            prev_score = -1
            actual_rank = 1
            
            for i, (sid, score) in enumerate(student_scores):
                # Standard dense ranking logic
                if score != prev_score:
                    actual_rank = rank
                prev_score = score
                
                cursor.execute(
                    "INSERT INTO leaderboard (student_id, highest_score, rank) VALUES (?, ?, ?)",
                    (sid, score, actual_rank)
                )
                rank += 1
                
            conn.commit()
        except Exception as e:
            print(f"Error syncing leaderboard: {e}")
            conn.rollback()
        finally:
            self.db.close()

    def display_leaderboard(self, current_student_id=None):
        """Displays the top 10 performers and the current student's own rank."""
        # Sync rankings first
        self.sync_ranks()

        print_header("Global Placement Leaderboard")

        # Fetch top 10 ranks
        sql = """
        SELECT l.rank, s.name, s.email, l.highest_score
        FROM leaderboard l
        JOIN students s ON l.student_id = s.id
        ORDER BY l.rank ASC, s.name ASC
        LIMIT 10
        """
        rows = self.db.query(sql, fetchall=True)

        if not rows:
            print_info("Leaderboard is empty. Be the first to secure a spot!")
            return

        # Print Leaderboard Table
        print(f"{PRIMARY}{'Rank':<8} {'Student Name':<25} {'Email':<25} {'Highest Score':<15}{RESET}")
        print(f"{SECONDARY}{'-'*75}{RESET}")
        
        for r in rows:
            rank_str = f"#{r['rank']}"
            score_str = f"{r['highest_score']:.1f}%"
            
            # Highlight current student if they appear in top 10
            if current_student_id:
                # Get current student email
                curr_email = self.db.query("SELECT email FROM students WHERE id = ?", (current_student_id,), fetchone=True)
                if curr_email and r['email'] == curr_email['email']:
                    print(f"{SUCCESS}{rank_str:<8} {r['name']:<25} {r['email']:<25} {score_str:<15}{RESET}")
                    continue
                    
            # Print standard row
            print(f"{rank_str:<8} {r['name']:<25} {r['email']:<25} {score_str:<15}")

        # Fetch current student's personal rank
        if current_student_id:
            sql_personal = """
            SELECT l.rank, l.highest_score
            FROM leaderboard l
            WHERE l.student_id = ?
            """
            p_res = self.db.query(sql_personal, (current_student_id,), fetchone=True)
            total_students = self.db.query("SELECT COUNT(*) as total FROM students", fetchone=True)['total']
            
            print(f"{SECONDARY}{'-'*75}{RESET}")
            if p_res:
                rank = p_res['rank']
                score = p_res['highest_score']
                print(f"{PRIMARY}Your Standing: Rank #{rank} / {total_students} students | Personal Best: {score:.1f}%{RESET}")
            else:
                print(f"{PRIMARY}Your Standing: Unranked | Take a test to rank on the leaderboard!{RESET}")
        print()
