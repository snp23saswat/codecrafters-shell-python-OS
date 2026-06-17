import os
import subprocess
import sys


def parse_arguments(input_line):
    """
    Parses an input line into a list of arguments, respecting single quotes,
    double quotes, and backslash escaping outside of quotes.
    """
    line = input_line.rstrip("\n")
    
    args = []
    current_arg = []
    
    # Track state: None (unquoted), "'" (single quotes), or '"' (double quotes)
    quote_state = None
    escape_next = False
    has_content = False  # Ensure empty strings like "" or '' are recognized as tokens

    for char in line:
        if escape_next:
            # Under the escaped state, the current character is treated literally
            current_arg.append(char)
            has_content = True
            escape_next = False
            continue

        if quote_state == "'":
            if char == "'":
                quote_state = None
                has_content = True
            else:
                current_arg.append(char)
                has_content = True
                
        elif quote_state == '"':
            if char == '"':
                quote_state = None
                has_content = True
            else:
                current_arg.append(char)
                has_content = True
                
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

    # Flush the final argument if the line didn't end with an unescaped space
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