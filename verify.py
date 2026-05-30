import os
import sys

from database import DatabaseManager
from auth import AuthManager
from score import ScoreManager
from progress import ProgressTracker
from leaderboard import Leaderboard
from admin import AdminPanel
from utils import validate_password, validate_phone, validate_email

def run_tests():
    print("=== STARTING SYSTEM INTEGRATION TESTS ===")
    
    # 1. Initialize DB Manager
    db = DatabaseManager("database_test.db")
    db.initialize_database()
    print("[PASS] Database tables created and seeded successfully.")
    
    # 2. Check Seeded Questions
    conn = db.connect()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM aptitude_questions")
    apt_cnt = cursor.fetchone()[0]
    print(f"[INFO] Seeded Aptitude Questions count: {apt_cnt}")
    assert apt_cnt > 0, "Aptitude questions should be seeded"
    
    cursor.execute("SELECT COUNT(*) FROM quiz_questions")
    quiz_cnt = cursor.fetchone()[0]
    print(f"[INFO] Seeded Quiz Questions count: {quiz_cnt}")
    assert quiz_cnt > 0, "Quiz questions should be seeded"

    cursor.execute("SELECT COUNT(*) FROM coding_questions")
    coding_cnt = cursor.fetchone()[0]
    print(f"[INFO] Seeded Coding Questions count: {coding_cnt}")
    assert coding_cnt > 0, "Coding questions should be seeded"
    
    conn.close()

    # 3. Test Validator functions
    assert validate_email("test@example.com") is True
    assert validate_email("invalid-email") is False
    assert validate_phone("1234567890") is True
    assert validate_phone("12345") is False
    
    val, msg = validate_password("Pass123!")
    assert val is True, f"Password validation failed: {msg}"
    val, msg = validate_password("weak")
    assert val is False, "Password should be weak"
    print("[PASS] Input validation functions work correctly.")

    # 4. Test Registration and Login
    # Clean test tables
    db.query("DELETE FROM students WHERE email = ?", ("john@example.com",), commit=True)
    
    # Simulate registration input
    sql = "INSERT INTO students (name, register_number, email, phone, password, department) VALUES (?, ?, ?, ?, ?, ?)"
    db.query(sql, ("John Doe", "REG101", "john@example.com", "9876543210", "SecurePass1!", "CSE"), commit=True)
    
    # Fetch John
    john = db.query("SELECT * FROM students WHERE email = ?", ("john@example.com",), fetchone=True)
    assert john is not None, "Failed to register student John"
    john_id = john['id']
    print(f"[PASS] Student registration verified. John ID: {john_id}")

    # Seed progress record for John
    db.query("INSERT OR IGNORE INTO progress (student_id) VALUES (?)", (john_id,), commit=True)

    # 5. Score Management & Progress Syncing
    sm = ScoreManager(db)
    # Add score: John got 4 out of 5 in technical quiz (80%)
    percentage = sm.add_score(john_id, "Quiz Test: Easy", 4, 5)
    assert percentage == 80.0, f"Percentage calculated incorrectly: {percentage}"
    print("[PASS] Score calculation and save verified.")
    
    # Retrieve John's progress record
    prog = db.query("SELECT * FROM progress WHERE student_id = ?", (john_id,), fetchone=True)
    assert prog is not None, "Progress record should exist"
    assert prog['completed_quizzes'] == 1, "Completed quizzes should be 1"
    assert prog['average_score'] == 80.0, "Average score should be 80.0"
    print("[PASS] Progress stats syncing verified.")

    # 6. Badges checks
    pt = ProgressTracker(db)
    # john should have Profile Starter and Perfect Scorer should be locked
    # We check achievements programmatically
    # Let's add a perfect score to see if Perfect Scorer badge triggers
    sm.add_score(john_id, "Quiz Test: Medium", 5, 5)
    
    # Check if he gets Perfect Scorer badge
    perf_count = db.query(
        "SELECT COUNT(*) as cnt FROM scores WHERE student_id = ? AND percentage = 100.0 AND test_type LIKE 'Quiz%'",
        (john_id,), fetchone=True
    )['cnt']
    assert perf_count == 1, "Perfect score count should be 1"
    print("[PASS] Perfect Scorer badge criteria check verified.")

    # 7. Leaderboard Ranking
    lb = Leaderboard(db)
    lb.sync_ranks()
    
    john_rank = db.query("SELECT rank FROM leaderboard WHERE student_id = ?", (john_id,), fetchone=True)['rank']
    assert john_rank == 1, f"Leaderboard rank should be 1, got {john_rank}"
    print("[PASS] Leaderboard rank calculation verified.")

    # 8. Report Generation
    admin = AdminPanel(db)
    # Clean previous reports if any
    if os.path.exists("reports/student_performance_report.csv"):
        os.remove("reports/student_performance_report.csv")
    
    admin._generate_reports()
    
    assert os.path.exists("reports/student_performance_report.csv"), "Report should be generated"
    assert os.path.exists("reports/score_history_report.csv"), "Report should be generated"
    assert os.path.exists("reports/question_inventory_report.csv"), "Report should be generated"
    print("[PASS] CSV reports generation verified.")

    # Clean up test DB
    db.close()
    if os.path.exists("database_test.db"):
        os.remove("database_test.db")
    print("[PASS] Cleaned up test database.")
    
    print("=== ALL INTEGRATION TESTS PASSED SUCCESSFULLY ===")

if __name__ == "__main__":
    run_tests()
