import sqlite3
import os
from utils import print_success, print_info, progress_bar

class DatabaseManager:
    def __init__(self, db_path="database.db"):
        self.db_path = db_path
        self.conn = None

    def connect(self):
        """Establishes and returns a database connection."""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row  # Access columns by name
        return self.conn

    def close(self):
        """Closes the connection."""
        if self.conn:
            self.conn.close()

    def query(self, sql, params=(), fetchone=False, fetchall=False, commit=False):
        """Helper to run queries with exception handling."""
        conn = self.connect()
        cursor = conn.cursor()
        result = None
        try:
            cursor.execute(sql, params)
            if commit:
                conn.commit()
            if fetchone:
                result = cursor.fetchone()
            elif fetchall:
                result = cursor.fetchall()
        except sqlite3.Error as e:
            print(f"Database Error: {e}")
            if commit:
                conn.rollback()
        finally:
            self.close()
        return result

    def execute_many(self, sql, params_list, commit=True):
        """Helper to execute bulk insert/updates."""
        conn = self.connect()
        cursor = conn.cursor()
        try:
            cursor.executemany(sql, params_list)
            if commit:
                conn.commit()
        except sqlite3.Error as e:
            print(f"Database Bulk Error: {e}")
            if commit:
                conn.rollback()
        finally:
            self.close()

    def initialize_database(self):
        """Creates the schemas and seeds the database with initial questions."""
        # Check if schema migration is needed for register_number or department
        conn = self.connect()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT department FROM students LIMIT 1")
        except sqlite3.OperationalError:
            # Column doesn't exist, drop tables to rebuild the schema cleanly
            cursor.execute("DROP TABLE IF EXISTS students")
            cursor.execute("DROP TABLE IF EXISTS progress")
            cursor.execute("DROP TABLE IF EXISTS leaderboard")
            cursor.execute("DROP TABLE IF EXISTS scores")
            cursor.execute("DROP TABLE IF EXISTS mock_test_results")
            cursor.execute("DROP TABLE IF EXISTS completed_coding")
            conn.commit()
        finally:
            conn.close()

        # Create Tables
        self.create_tables()
        self.seed_data()

    def create_tables(self):
        """Creates all application tables."""
        conn = self.connect()
        cursor = conn.cursor()

        # 1. Students Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            register_number TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT NOT NULL,
            password TEXT NOT NULL,
            department TEXT NOT NULL
        )
        """)

        # 2. Admin Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
        """)

        # 3. Aptitude Questions Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS aptitude_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            question TEXT NOT NULL,
            option1 TEXT NOT NULL,
            option2 TEXT NOT NULL,
            option3 TEXT NOT NULL,
            option4 TEXT NOT NULL,
            correct_answer TEXT NOT NULL,
            explanation TEXT NOT NULL
        )
        """)

        # 4. Coding Questions Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS coding_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            question TEXT NOT NULL,
            sample_input TEXT NOT NULL,
            sample_output TEXT NOT NULL,
            constraints TEXT NOT NULL,
            explanation TEXT NOT NULL
        )
        """)

        # 5. Quiz Questions Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiz_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            difficulty TEXT NOT NULL,
            question TEXT NOT NULL,
            option1 TEXT NOT NULL,
            option2 TEXT NOT NULL,
            option3 TEXT NOT NULL,
            option4 TEXT NOT NULL,
            correct_answer TEXT NOT NULL,
            marks INTEGER DEFAULT 1
        )
        """)

        # 6. Scores Table (Includes test_type: Aptitude Practice, Quiz Test, Mock Section etc.)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            test_type TEXT NOT NULL,
            score REAL NOT NULL,
            percentage REAL NOT NULL,
            date TEXT NOT NULL,
            details TEXT,
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        )
        """)

        # 7. Mock Test Results Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS mock_test_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            score REAL NOT NULL,
            percentage REAL NOT NULL,
            date TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        )
        """)

        # 8. Completed Coding Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS completed_coding (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            code_submitted TEXT,
            date_completed TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
            FOREIGN KEY (question_id) REFERENCES coding_questions(id) ON DELETE CASCADE,
            UNIQUE(student_id, question_id)
        )
        """)

        # 9. Progress Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER UNIQUE NOT NULL,
            completed_quizzes INTEGER DEFAULT 0,
            completed_mock_tests INTEGER DEFAULT 0,
            average_score REAL DEFAULT 0.0,
            strong_area TEXT DEFAULT 'None',
            weak_area TEXT DEFAULT 'None',
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        )
        """)

        # 10. Leaderboard Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS leaderboard (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER UNIQUE NOT NULL,
            highest_score REAL NOT NULL,
            rank INTEGER,
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        )
        """)

        conn.commit()
        conn.close()

    def seed_data(self):
        """Seeds tables with default data if empty."""
        conn = self.connect()
        cursor = conn.cursor()

        # Seed Admin
        cursor.execute("SELECT COUNT(*) FROM admin")
        if cursor.fetchone()[0] == 0:
            cursor.execute("INSERT INTO admin (username, password) VALUES (?, ?)", ("admin", "admin123"))

        # Seed Aptitude Questions
        cursor.execute("SELECT COUNT(*) FROM aptitude_questions")
        if cursor.fetchone()[0] == 0:
            apt_seeds = [
                # Quantitative Aptitude
                ("Quantitative Aptitude", "Easy", 
                 "A train running at the speed of 60 km/hr crosses a pole in 9 seconds. What is the length of the train?", 
                 "120 metres", "180 metres", "324 metres", "150 metres", "150 metres", 
                 "Length = Speed * Time. Speed = 60 * (5/18) m/sec = 50/3 m/sec. Time = 9 seconds. Length = (50/3) * 9 = 150 metres."),
                ("Quantitative Aptitude", "Medium", 
                 "A, B and C can do a piece of work in 20, 30 and 60 days respectively. In how many days can A do the work if he is assisted by B and C on every third day?", 
                 "12 days", "15 days", "16 days", "18 days", "15 days", 
                 "A's 2 days work = 2/20 = 1/10. Work done by A, B, C on 3rd day = 1/20 + 1/30 + 1/60 = 6/60 = 1/10. Total work in 3 days = 1/10 + 1/10 = 1/5. Thus, 5 * 3 = 15 days needed."),
                ("Quantitative Aptitude", "Hard", 
                 "Find the probability that a leap year selected at random will contain 53 Sundays.", 
                 "1/7", "2/7", "3/7", "5/7", "2/7", 
                 "A leap year has 366 days = 52 weeks and 2 extra days. These 2 extra days can be (Sat,Sun), (Sun,Mon), (Mon,Tue)... There are 7 combinations. Two combinations have Sundays. Probability is 2/7."),
                
                # Logical Reasoning
                ("Logical Reasoning", "Easy", 
                 "Point to a lady, Anil said, 'She is the daughter of the woman who is the mother of the husband of my mother'. Who is the lady to Anil?", 
                 "Aunt", "Sister", "Grandmother", "Mother", "Aunt", 
                 "Anil's mother's husband is Anil's father. Father's mother is grandmother. Grandmother's daughter is father's sister, which makes her Anil's aunt."),
                ("Logical Reasoning", "Medium", 
                 "If 'PRODIGY' is coded as 'RTQFKIa', then how is 'COBALT' coded?", 
                 "EQDCKV", "DQDBNV", "EPDCNV", "EQDCNV", "EQDCNV", 
                 "The code shifts letters by +2 positions in the alphabet: C(+2)->E, O(+2)->Q, B(+2)->D, A(+2)->C, L(+2)->N, T(+2)->V. Hence, EQDCNV."),
                ("Logical Reasoning", "Hard", 
                 "Look at this series: 7, 10, 8, 11, 9, 12, ... What number should come next?", 
                 "7", "10", "12", "13", "10", 
                 "This is an alternating addition and subtraction series. First, 3 is added, then 2 is subtracted. (7+3=10, 10-2=8, 8+3=11, 11-2=9, 9+3=12, 12-2=10)."),

                # Verbal Ability
                ("Verbal Ability", "Easy", 
                 "Choose the word that is most nearly opposite in meaning to: 'ANOMALOUS'", 
                 "Normal", "Vague", "Irregular", "Hostile", "Normal", 
                 "Anomalous means deviating from what is standard, normal, or expected. Its opposite is normal."),
                ("Verbal Ability", "Medium", 
                 "Identify the correct passive voice of: 'The chef cooked the fine meal.'", 
                 "The fine meal was cooked by the chef.", "The fine meal is cooked by the chef.", "The fine meal had been cooked by the chef.", "The fine meal cooked the chef.", "The fine meal was cooked by the chef.", 
                 "Passive voice of simple past (cooked) uses 'was/were + past participle (cooked)'. Meal is singular, so 'was cooked by the chef'."),
                ("Verbal Ability", "Hard", 
                 "Read the sentence to find if there is any grammatical error: 'Neither of the two candidates who had applied for the job were selected.'", 
                 "Neither of the two", "candidates who had applied", "for the job were selected", "No error", "for the job were selected", 
                 "The subject is 'Neither', which is singular. Thus, it should be 'was selected' instead of 'were selected'. Error lies in the third option.")
            ]
            cursor.executemany("""
            INSERT INTO aptitude_questions (category, difficulty, question, option1, option2, option3, option4, correct_answer, explanation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, apt_seeds)

        # Seed Coding Questions
        cursor.execute("SELECT COUNT(*) FROM coding_questions")
        if cursor.fetchone()[0] == 0:
            coding_seeds = [
                ("Arrays", "Easy",
                 "Write a program to reverse a given array of integers.",
                 "First line: integer N (size of array). Second line: N space-separated integers representing the array elements.",
                 "Space-separated reversed array.",
                 "1 <= N <= 10^3\n-10^6 <= arr[i] <= 10^6",
                 "Slice or index backwards to print the elements from end to start. Example:\nInput:\n5\n1 2 3 4 5\nOutput:\n5 4 3 2 1"),
                 
                ("Strings", "Easy",
                 "Write a program that takes a string and prints it in reverse.",
                 "A single line containing a string.",
                 "The reversed string.",
                 "String length <= 100 characters.",
                 "Read string and reverse it. Example:\nInput:\nhello\nOutput:\nolleh"),

                ("Searching", "Medium",
                 "Perform linear search to find index of target key. Return index (0-indexed) if found, else return -1.",
                 "First line: N (array size). Second line: N space-separated integers. Third line: target integer.",
                 "Index of target or -1.",
                 "1 <= N <= 10^4",
                 "Iterate through the array and compare each element to target. Example:\nInput:\n5\n10 20 30 40 50\n30\nOutput:\n2"),

                ("Sorting", "Medium",
                 "Sort an array of N integers in ascending order using Bubble Sort.",
                 "First line: N (size). Second line: N space-separated integers.",
                 "Space-separated sorted array.",
                 "1 <= N <= 100",
                 "Repeatedly step through the list, compare adjacent elements and swap them if they are in the wrong order. Example:\nInput:\n4\n4 2 9 1\nOutput:\n1 2 4 9"),

                ("Recursion", "Hard",
                 "Compute the Nth Fibonacci number recursively (0-indexed: F(0)=0, F(1)=1, F(2)=1, F(3)=2...).",
                 "A single integer N.",
                 "Nth Fibonacci number.",
                 "0 <= N <= 30",
                 "Use recursion F(n) = F(n-1) + F(n-2). Example:\nInput:\n6\nOutput:\n8"),

                ("Linked List", "Medium",
                 "Simulate a linked list insertion and print all values. Given a list of inputs, append each to a linked list and output the list nodes separated by '->'.",
                 "First line: N (number of items). Second line: N space-separated elements.",
                 "Elements formatted with '->' in between.",
                 "1 <= N <= 100",
                 "Create Node and LinkedList classes. Example:\nInput:\n3\n1 2 3\nOutput:\n1->2->3"),

                ("Stack & Queue", "Medium",
                 "Check if parenthesized string has balanced braces using a Stack. Print 'Balanced' or 'Unbalanced'.",
                 "A string of brackets: (), {}, [].",
                 "'Balanced' or 'Unbalanced'.",
                 "Length <= 1000",
                 "Use stack. Push open brackets, pop and verify on close brackets. Example:\nInput:\n{[()]}\nOutput:\nBalanced"),

                ("Dynamic Programming", "Hard",
                 "Given N steps, find total unique ways to reach the top. You can climb 1 or 2 steps at a time. (Climbing Stairs).",
                 "An integer N.",
                 "Total ways.",
                 "1 <= N <= 40",
                 "Let dp[i] be the ways to reach step i. dp[i] = dp[i-1] + dp[i-2]. Example:\nInput:\n3\nOutput:\n3")
            ]
            cursor.executemany("""
            INSERT INTO coding_questions (category, difficulty, question, sample_input, sample_output, constraints, explanation)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, coding_seeds)

        # Seed Quiz Questions
        cursor.execute("SELECT COUNT(*) FROM quiz_questions")
        if cursor.fetchone()[0] == 0:
            quiz_seeds = [
                ("Easy", "Which of the following is not a valid identifier in Python?", "val_1", "_val", "1_val", "val", "1_val", 1),
                ("Easy", "What is the correct syntax to output 'Hello World' in Python?", "print('Hello World')", "echo('Hello World')", "p('Hello World')", "printf('Hello World')", "print('Hello World')", 1),
                ("Easy", "Which database is integrated by default inside Python?", "MySQL", "PostgreSQL", "SQLite", "MongoDB", "SQLite", 1),
                
                ("Medium", "What is the output of: print(type(1/2)) in Python 3?", "<class 'int'>", "<class 'float'>", "<class 'double'>", "<class 'num'>", "<class 'float'>", 2),
                ("Medium", "Which of the following is used to manage database transactions?", "COMMIT and ROLLBACK", "SELECT and INSERT", "CREATE and DROP", "GRANT and REVOKE", "COMMIT and ROLLBACK", 2),
                ("Medium", "What is the time complexity of searching in a Hash Map in average case?", "O(1)", "O(log N)", "O(N)", "O(N log N)", "O(1)", 2),

                ("Hard", "Which of the following sorting algorithms is not stable in its typical implementation?", "Merge Sort", "Insertion Sort", "Bubble Sort", "Quick Sort", "Quick Sort", 3),
                ("Hard", "What is the purpose of 'sys.argv' in Python?", "To store process ids", "To import external modules", "To access command line arguments", "To print system paths", "To access command line arguments", 3),
                ("Hard", "Which ACID property ensures that a database transaction is completed entirely or not at all?", "Atomicity", "Consistency", "Isolation", "Durability", "Atomicity", 3)
            ]
            cursor.executemany("""
            INSERT INTO quiz_questions (difficulty, question, option1, option2, option3, option4, correct_answer, marks)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, quiz_seeds)

        conn.commit()
        conn.close()

if __name__ == "__main__":
    db = DatabaseManager()
    db.initialize_database()
    print_success("Database initialized successfully.")
