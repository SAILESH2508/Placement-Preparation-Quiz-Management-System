import os
import re
import sys
import time
import getpass
try:
    import colorama
    from colorama import Fore, Back, Style
    colorama.init(autoreset=True)
    HAS_COLORAMA = True
except ImportError:
    HAS_COLORAMA = False

# Try to reconfigure stdout/stderr to utf-8 to prevent UnicodeEncodeError on Windows
try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
except AttributeError:
    pass

# Fallback styles if colorama is not available
class MockStyle:
    def __getattr__(self, name):
        return ""

# Custom Truecolor RGB definitions for requested theme: Red, Blue, Orange, Yellow, Green
RED = "\033[38;2;255;82;82m"
BLUE = "\033[38;2;30;100;230m"
ORANGE = "\033[38;2;255;171;64m"
YELLOW = "\033[38;2;255;255;0m"
GREEN = "\033[38;2;0;230;118m"
RESET = "\033[0m"
BRIGHT = "\033[1m"

PRIMARY = BLUE
SECONDARY = ORANGE
SUCCESS = GREEN
ERROR = RED
WARNING = YELLOW
INFO = BLUE
MUTED = "\033[2m"
BG_GREEN = "\033[48;2;0;230;118;38;2;0;0;0m"
BG_RED = "\033[48;2;255;82;82;38;2;255;255;255m"
BG_CYAN = "\033[48;2;64;196;255;38;2;0;0;0m"

THEME_COLORS = [RED, BLUE, ORANGE, YELLOW, GREEN]

# Global index to cycle solid colors for UI block divisions
_color_idx = 0

def get_next_color():
    """Cycles through theme colors, returning one solid color for a visual part."""
    global _color_idx
    c = THEME_COLORS[_color_idx % len(THEME_COLORS)]
    _color_idx += 1
    return c

def clear_screen():
    """Clears the console screen."""
    os.system('cls' if os.name == 'nt' else 'clear')

def print_header(title):
    """Prints a beautiful framed header block in a single solid color."""
    color = get_next_color()
    border = f"{color}{'=' * 60}{RESET}"
    print(border)
    print(f"{color}{BRIGHT}{title.upper():^60}{RESET}")
    print(border)

def print_sub_header(title):
    """Prints a styled sub-header with single color borders."""
    color = get_next_color()
    border = f"{color}{'-' * 20}{RESET}"
    print(f"\n{border} {BRIGHT}{title}{RESET} {border}")

def print_success(msg):
    """Prints a green success message."""
    print(f"{SUCCESS}[+] {msg}{RESET}")

def print_error(msg):
    """Prints a red error message."""
    print(f"{ERROR}[-] {msg}{RESET}")

def print_warning(msg):
    """Prints a yellow warning message."""
    print(f"{WARNING}[!] {msg}{RESET}")

def print_info(msg):
    """Prints a blue information message."""
    print(f"{SECONDARY}[i] {msg}{RESET}")

def print_badge(name, description):
    """Prints an earned badge format."""
    badge_box = f"{BG_GREEN} * BADGE UNLOCKED: {name} * {RESET}"
    print(f"\n{badge_box}")
    print(f"{SUCCESS}>> {description}{RESET}\n")

def print_menu(title, items):
    """Prints a beautifully styled list of choices, cycling option colors line-by-line."""
    # Header is printed in a single solid color
    color = get_next_color()
    print_header(title)
    for idx, item in enumerate(items, 1):
        # Each menu item line is printed in a single solid color
        item_color = THEME_COLORS[(idx - 1) % len(THEME_COLORS)]
        print(f"  {item_color}[ {idx:<2} ]  {item}{RESET}")
    print(f"{color}{'=' * 60}{RESET}")

def spinner_animation(duration=1.2, text="Loading"):
    """Displays a spinning cursor animation for console visual effect."""
    if not sys.stdout.isatty():
        time.sleep(duration)
        return
    spinner = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    end_time = time.time() + duration
    i = 0
    sys.stdout.write(f"{PRIMARY}{text} {RESET}")
    sys.stdout.flush()
    while time.time() < end_time:
        sys.stdout.write(f"\r{PRIMARY}{text} {spinner[i % len(spinner)]}{RESET}")
        sys.stdout.flush()
        time.sleep(0.08)
        i += 1
    sys.stdout.write(f"\r{PRIMARY}{text} Done!{' ' * 10}\n{RESET}")
    sys.stdout.flush()

def progress_bar(duration=1.0, text="Initializing Database"):
    """Displays a loading progress bar."""
    if not sys.stdout.isatty():
        time.sleep(duration)
        return
    steps = 20
    sleep_interval = duration / steps
    for i in range(steps + 1):
        percent = int((i / steps) * 100)
        filled = "=" * i
        spaces = " " * (steps - i)
        sys.stdout.write(f"\r{PRIMARY}{text} [{filled}{spaces}] {percent}%{RESET}")
        sys.stdout.flush()
        time.sleep(sleep_interval)
    sys.stdout.write("\n")

def validate_email(email):
    """Validates email format."""
    pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
    return re.match(pattern, email) is not None

def validate_phone(phone):
    """Validates 10-digit phone format."""
    pattern = r'^\d{10}$'
    return re.match(pattern, phone) is not None

def validate_password(password):
    """
    Validates strong password:
    - Min 8 characters
    - At least 1 uppercase letter
    - At least 1 lowercase letter
    - At least 1 number
    - At least 1 special character
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not any(char.isupper() for char in password):
        return False, "Password must contain at least one uppercase letter."
    if not any(char.islower() for char in password):
        return False, "Password must contain at least one lowercase letter."
    if not any(char.isdigit() for char in password):
        return False, "Password must contain at least one digit."
    if not any(char in "!@#$%^&*()-_=+[{]};:'\",<.>/?`~" for char in password):
        return False, "Password must contain at least one special character (e.g. !@#$)."
    return True, ""

def get_valid_input(prompt, validator_fn=None, error_msg="Invalid entry", secure=False):
    """Prompt user for input and validate. Re-prompts until valid."""
    while True:
        try:
            if secure:
                # getpass hides user typing
                val = getpass.getpass(f"{PRIMARY}{prompt}{RESET}").strip()
            else:
                val = input(f"{PRIMARY}{prompt}{RESET}").strip()
                
            if not val:
                print_error("Input cannot be empty. Please try again.")
                continue
                
            if validator_fn:
                if isinstance(validator_fn, tuple) or isinstance(validator_fn, list):
                    # For password validator which returns (bool, message)
                    is_valid, msg = validator_fn(val)
                    if is_valid:
                        return val
                    else:
                        print_error(f"{error_msg} ({msg})")
                else:
                    if validator_fn(val):
                        return val
                    else:
                        print_error(error_msg)
            else:
                return val
        except (KeyboardInterrupt, SystemExit):
            print("\n")
            print_error("Input cancelled by user.")
            sys.exit(0)

def get_choice_input(prompt, choices):
    """Retrieves input and validates it is one of the choices."""
    choices_str = ", ".join(str(c) for c in choices)
    while True:
        val = input(f"{PRIMARY}{prompt} ({choices_str}): {RESET}").strip()
        if val in [str(c) for c in choices]:
            return val
        print_error(f"Invalid selection. Please choose from: {choices_str}")
