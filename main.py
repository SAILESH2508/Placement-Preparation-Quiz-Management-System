import sys
from database import DatabaseManager
from auth import AuthManager
from admin import AdminPanel
from student_dashboard import StudentDashboard
from utils import (
    print_header, print_success, print_error, print_warning, print_info,
    get_choice_input, clear_screen, spinner_animation, PRIMARY, SECONDARY, SUCCESS, RESET, print_menu
)

def display_ascii_logo():
    """Prints a beautiful, stylized terminal landing banner in a solid color."""
    from utils import BLUE, RED, GREEN, ORANGE, YELLOW, RESET, BRIGHT
    
    border_red = f"{RED}{'=' * 61}{RESET}"
    border_green = f"{GREEN}{'=' * 61}{RESET}"
    
    line1 = f"{BLUE}   ____  _                                      _    {RESET}"
    line2 = f"{BLUE}  |  _ \| | __ _  ___ ___ _ __ ___   ___ _ __ | |_  {RESET}"
    line3 = f"{BLUE}  | |_) | |/ _` |/ __/ _ \ '_ ` _ \ / _ \ '_ \| __| {RESET}"
    line4 = f"{BLUE}  |  __/| | (_| | (_|  __/ | | | | |  __/ | | | |_  {RESET}"
    line5 = f"{BLUE}  |_|   |_|\__,_|\___\___|_| |_| |_|\___|_| |_|\__| {RESET}"
    
    title = f"{YELLOW}{BRIGHT}           PREPARATION & QUIZ MANAGEMENT SYSTEM     {RESET}"
    subtitle = f"{ORANGE}{BRIGHT}             Empowering Students for Success{RESET}"
    
    print(border_red)
    print(line1)
    print(line2)
    print(line3)
    print(line4)
    print(line5)
    print()
    print(title)
    print(border_green)
    print(subtitle)
    print(border_red)

def main():
    """Application starting point."""
    clear_screen()
    display_ascii_logo()
    
    # 1. Initialize Database
    db_manager = DatabaseManager("database.db")
    try:
        spinner_animation(duration=1.0, text="Initializing Database Manager")
        db_manager.initialize_database()
        print_success("Database initialized and verified.")
    except Exception as e:
        print_error(f"Failed to start database: {e}")
        sys.exit(1)

    # 2. Setup Modules
    auth_manager = AuthManager(db_manager)
    admin_panel = AdminPanel(db_manager)
    dashboard = StudentDashboard(db_manager, auth_manager)

    # 3. Landing page loop
    while True:
        clear_screen()
        display_ascii_logo()
        
        print_menu("Landing Options", [
            "Student Login",
            "Student Registration",
            "Forgot Password (Reset)",
            "Administrator Panel",
            "Exit System"
        ])

        choice = get_choice_input("Select Entry Mode", [1, 2, 3, 4, 5])

        if choice == "5":
            clear_screen()
            print_header("Thank You for Using Placement Prep!")
            print_info("Wishing you the very best in your upcoming campus placements!")
            print(f"\n{PRIMARY}Good Bye!{RESET}\n")
            sys.exit(0)
            
        elif choice == "1":
            clear_screen()
            display_ascii_logo()
            student = auth_manager.login()
            if student:
                spinner_animation(duration=0.8, text="Redirecting to Student Dashboard")
                clear_screen()
                dashboard.start_dashboard(student)
            else:
                input("\nPress Enter to return...")

        elif choice == "2":
            clear_screen()
            display_ascii_logo()
            auth_manager.register()
            input("\nPress Enter to return...")

        elif choice == "3":
            clear_screen()
            display_ascii_logo()
            auth_manager.forgot_password()
            input("\nPress Enter to return...")

        elif choice == "4":
            clear_screen()
            display_ascii_logo()
            if admin_panel.login():
                spinner_animation(duration=0.8, text="Redirecting to Admin Panel")
                clear_screen()
                admin_panel.start_panel()
            else:
                input("\nPress Enter to return...")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n")
        print_warning("Program interrupted by user. Exiting cleanly...")
        sys.exit(0)
