import os
import subprocess
import sys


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

    # Switch to index tracking to peek ahead at upcoming characters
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
                # Look ahead to see what the backslash is attempting to escape
                if i + 1 < len(line):
                    next_char = line[i + 1]
                    if next_char in ('"', '\\', '$', '`'):
                        # Valid escape: Append the escaped character, skip the backslash
                        current_arg.append(next_char)
                        has_content = True
                        i += 2  # Move past both the backslash and the escaped character
                    else:
                        # Invalid escape inside double quotes: Keep the backslash literally
                        current_arg.append(char)
                        has_content = True
                        i += 1
                else:
                    # Trailing backslash at the very end of double quotes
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
    BUILTINS = {"exit", "echo", "type"}

    while True:
        sys.stdout.write("$ ")
        sys.stdout.flush()

        input_line = sys.stdin.readline()

        if not input_line:
            break

        components = parse_arguments(input_line)

        if not components:
            continue

        command = components[0]
        args = components[1:]

        # --- Builtin Command Routing ---
        if command == "exit":
            sys.exit(0)

        elif command == "echo":
            output = " ".join(args)
            sys.stdout.write(f"{output}\n")
            sys.stdout.flush()

        elif command == "type":
            if args:
                target_command = args[0]
                if target_command in BUILTINS:
                    sys.stdout.write(f"{target_command} is a shell builtin\n")
                else:
                    exec_path = get_executable_path(target_command)
                    if exec_path:
                        sys.stdout.write(f"{target_command} is {exec_path}\n")
                    else:
                        sys.stdout.write(f"{target_command}: not found\n")
            sys.stdout.flush()

        # --- External Program Routing ---
        else:
            exec_path = get_executable_path(command)
            
            if exec_path:
                try:
                    subprocess.run([command] + args, executable=exec_path)
                except Exception as e:
                    sys.stdout.write(f"Error executing {command}: {e}\n")
                    sys.stdout.flush()
            else:
                original_input = " ".join(components)
                sys.stdout.write(f"{original_input}: command not found\n")
                sys.stdout.flush()


if __name__ == "__main__":
    main()