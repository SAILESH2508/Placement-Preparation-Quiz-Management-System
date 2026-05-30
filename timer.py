import sys
import time
import os

# Try importing Windows-specific console modules
IS_WINDOWS = os.name == 'nt'
if IS_WINDOWS:
    import msvcrt
    import ctypes
else:
    import select

def set_console_title(title):
    """Sets the console window title."""
    if IS_WINDOWS:
        try:
            ctypes.windll.kernel32.SetConsoleTitleW(str(title))
        except Exception:
            pass
    else:
        # UNIX ANSI escape sequence to set title
        sys.stdout.write(f"\033]0;{title}\007")
        sys.stdout.flush()

def timed_input(prompt, timeout_seconds):
    """
    Reads input from the console with a timeout.
    Displays a countdown timer in the window title.
    Raises TimeoutError if the time expires.
    """
    # Reset title upon entry
    set_console_title("Placement Preparation & Quiz Management System")

    # Fallback for non-Windows systems
    if not IS_WINDOWS:
        print(prompt, end="", flush=True)
        rlist, _, _ = select.select([sys.stdin], [], [], timeout_seconds)
        if rlist:
            return sys.stdin.readline().strip()
        else:
            print("\n")
            raise TimeoutError("Time is up!")

    # Flush keyboard buffer
    while msvcrt.kbhit():
        msvcrt.getch()

    start_time = time.time()
    input_str = ""
    
    # Print the prompt
    sys.stdout.write(prompt)
    sys.stdout.flush()

    last_remaining = -1
    
    try:
        while True:
            elapsed = time.time() - start_time
            remaining = int(timeout_seconds - elapsed)

            if remaining <= 0:
                set_console_title("Placement System - TIME EXPIRED!")
                print("\n")
                raise TimeoutError("Time limit exceeded!")

            # Update the window title with countdown
            if remaining != last_remaining:
                set_console_title(f"TIME REMAINING: {remaining}s | Placement System")
                last_remaining = remaining

            # Check if key is pressed
            if msvcrt.kbhit():
                char = msvcrt.getwche()
                
                # Check for Enter key
                if char == '\r' or char == '\n':
                    print() # move to next line
                    set_console_title("Placement Preparation & Quiz Management System")
                    return input_str
                
                # Check for Backspace
                elif char == '\b':
                    if len(input_str) > 0:
                        input_str = input_str[:-1]
                        # Move cursor back, write space, and move cursor back again
                        sys.stdout.write(" \b")
                        sys.stdout.flush()
                    else:
                        # Write space and back to correct formatting for backspacing empty prompt
                        sys.stdout.write(" ")
                        sys.stdout.flush()
                
                # Filter out system keys (like arrow keys which send null/escape prefix bytes)
                elif ord(char) == 0 or ord(char) == 224:
                    # Arrow keys send 2 bytes (0 or 224 followed by the keycode).
                    # Consume the next byte to clean buffer
                    if msvcrt.kbhit():
                        msvcrt.getch()
                
                # Printable characters
                elif ord(char) >= 32:
                    input_str += char

            time.sleep(0.02)
            
    except (KeyboardInterrupt, SystemExit):
        set_console_title("Placement Preparation & Quiz Management System")
        raise
