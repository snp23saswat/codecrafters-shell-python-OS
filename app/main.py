import os
import readline
import subprocess
import sys

# Define the set of recognized shell builtins
BUILTINS = ["exit", "echo", "type"]

# Track completion state to differentiate between the first and second TAB press
LAST_COMPLETION_TEXT = ""
TAB_COUNT = 0


def get_all_matches(text):
    """
    Scans both builtins and directories in PATH to find all executable matches
    starting with 'text'. Returns a sorted list of unique command names.
    """
    matches = set()

    # 1. Check builtins
    for b in BUILTINS:
        if b.startswith(text):
            matches.add(b)

    # 2. Check executables in PATH directories
    path_env = os.environ.get("PATH")
    if path_env:
        path_separator = ";" if os.name == "nt" else ":"
        directories = path_env.split(path_separator)

        for directory in directories:
            if not os.path.isdir(directory):
                continue
            try:
                for filename in os.listdir(directory):
                    if filename.startswith(text):
                        full_path = os.path.join(directory, filename)
                        if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
                            matches.add(filename)
            except Exception:
                continue

    return sorted(list(matches))


def shell_completer(text, state):
    """
    Standard GNU Readline completer. If a unique match exists, it handles it.
    If multiple matches exist, it passes them down to our display hook.
    """
    global LAST_COMPLETION_TEXT, TAB_COUNT

    # If the user is typing something new, reset our tab tracking state
    current_line = readline.get_line_buffer()
    if current_line != LAST_COMPLETION_TEXT:
        LAST_COMPLETION_TEXT = current_line
        TAB_COUNT = 0

    matches = get_all_matches(text)
    
    if state < len(matches):
        # If there's exactly one match, append a trailing space
        if len(matches) == 1:
            return matches[state] + " "
        return matches[state]
    else:
        return None


def custom_matches_display(substitution, matches, longest_match_len):
    """
    Overrides how readline presents multiple matches when the user hits TAB.
    """
    global TAB_COUNT
    TAB_COUNT += 1

    if TAB_COUNT == 1:
        # On the first TAB press, ring the terminal bell (\x07)
        sys.stdout.write("\x07")
        sys.stdout.flush()
    elif TAB_COUNT >= 2:
        # On the second TAB press, format and print matches on a new line
        # The 'matches' list provided by readline includes the prefix at index 0,
        # so we filter it out to get the actual unique command options.
        actual_matches = sorted(list(set(matches[1:])))
        
        # Display matches separated by two spaces on a new line
        sys.stdout.write("\n" + "  ".join(actual_matches) + "\n")
        
        # Re-render the shell prompt and the user's active buffer
        sys.stdout.write(f"$ {readline.get_line_buffer()}")
        sys.stdout.flush()
        
        # Force readline to recognize the cursor position after manual terminal updates
        readline.redisplay()


def parse_arguments(input_line):
    """
    Parses an input line into a list of arguments, respecting single quotes,
    double quotes, backslashes outside quotes, and conditional backslashes inside double quotes.
    """
    line = input_line.rstrip("\n")
    
    args = []
    current_arg = []
    
    quote_state = None
    escape_next = False
    has_content = False

    i = 0
    while i < len(line):
        char = line[i]

        if escape_next:
            current_arg.append(char)
            has_content = True
            escape_next = False
            i += 1
            continue

        if quote_state == "'":
            if char == "'":
                quote_state = None
                has_content = True
            else:
                current_arg.append(char)
                has_content = True
            i += 1
                
        elif quote_state == '"':
            if char == '"':
                quote_state = None
                has_content = True
                i += 1
            elif char == "\\":
                if i + 1 < len(line):
                    next_char = line[i + 1]
                    if next_char in ('"', '\\', '$', '`'):
                        current_arg.append(next_char)
                        has_content = True
                        i += 2
                    else:
                        current_arg.append(char)
                        has_content = True
                        i += 1
                else:
                    current_arg.append(char)
                    has_content = True
                    i += 1
            else:
                current_arg.append(char)
                has_content = True
                i += 1
                
        else:  # Unquoted state
            if char == "\\":
                escape_next = True
            elif char == "'":
                quote_state = "'"
                has_content = True
            elif char == '"':
                quote_state = '"'
                has_content = True
            elif char.isspace():
                if has_content:
                    args.append("".join(current_arg))
                    current_arg = []
                    has_content = False
            else:
                current_arg.append(char)
                has_content = True
            i += 1

    if has_content:
        args.append("".join(current_arg))

    return args


def get_executable_path(command):
    """
    Searches the PATH environment variable for a matching executable.
    """
    path_env = os.environ.get("PATH")
    if not path_env:
        return None

    path_separator = ";" if os.name == "nt" else ":"
    directories = path_env.split(path_separator)

    for directory in directories:
        full_path = os.path.join(directory, command)
        if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
            return full_path

    return None


def main():
    # --- Readline Configuration ---
    readline.set_completer(shell_completer)
    readline.parse_and_bind("tab: complete")
    
    # Register our custom intercept hook for handling multiple matches
    readline.set_completion_display_matches_hook(custom_matches_display)

    while True:
        try:
            input_line = input("$ ")
        except EOFError:
            break

        components = parse_arguments(input_line)

        if not components:
            continue

        # --- Redirection Parsing Layer ---
        redirect_stdout_file = None
        redirect_stderr_file = None
        file_mode = "w"
        
        if len(components) >= 3:
            operator = components[-2]
            if operator in (">", "1>"):
                redirect_stdout_file = components[-1]
                components = components[:-2]
                file_mode = "w"
            elif operator in (">>", "1>>"):
                redirect_stdout_file = components[-1]
                components = components[:-2]
                file_mode = "a"
            elif operator == "2>":
                redirect_stderr_file = components[-1]
                components = components[:-2]
                file_mode = "w"
            elif operator == "2>>":
                redirect_stderr_file = components[-1]
                components = components[:-2]
                file_mode = "a"

        if not components:
            continue

        command = components[0]
        args = components[1:]

        stdout_target = sys.stdout
        stderr_target = sys.stderr
        file_handle = None
        
        active_redirect_file = redirect_stdout_file or redirect_stderr_file
        if active_redirect_file:
            try:
                parent_dir = os.path.dirname(active_redirect_file)
                if parent_dir:
                    os.makedirs(parent_dir, exist_ok=True)
                file_handle = open(active_redirect_file, file_mode)
                
                if redirect_stdout_file:
                    stdout_target = file_handle
                else:
                    stderr_target = file_handle
            except Exception as e:
                sys.stderr.write(f"shell: redirection error: {e}\n")
                sys.stderr.flush()
                if file_handle:
                    file_handle.close()
                continue

        # --- Builtin Command Routing ---
        if command == "exit":
            if file_handle:
                file_handle.close()
            sys.exit(0)

        elif command == "echo":
            output = " ".join(args)
            stdout_target.write(f"{output}\n")
            stdout_target.flush()

        elif command == "type":
            if args:
                target_command = args[0]
                if target_command in BUILTINS:
                    stdout_target.write(f"{target_command} is a shell builtin\n")
                else:
                    exec_path = get_executable_path(target_command)
                    if exec_path:
                        stdout_target.write(f"{target_command} is {exec_path}\n")
                    else:
                        stdout_target.write(f"{target_command}: not found\n")
            stdout_target.flush()

        # --- External Program Routing ---
        else:
            exec_path = get_executable_path(command)
            
            if exec_path:
                try:
                    sub_stdout = file_handle if redirect_stdout_file else None
                    sub_stderr = file_handle if redirect_stderr_file else None
                    
                    subprocess.run(
                        [command] + args, 
                        executable=exec_path, 
                        stdout=sub_stdout, 
                        stderr=sub_stderr
                    )
                except Exception as e:
                    stderr_target.write(f"Error executing {command}: {e}\n")
                    stderr_target.flush()
            else:
                original_input = " ".join(components + ([operator, active_redirect_file] if active_redirect_file else []))
                stderr_target.write(f"{original_input}: command not found\n")
                stderr_target.flush()

        if file_handle:
            file_handle.close()


if __name__ == "__main__":
    main()