import os
import subprocess
import sys


def parse_arguments(input_line):
    """
    Parses an input line into a list of arguments, respecting single quotes
    and concatenating adjacent strings.
    """
    # Strip the trailing newline character
    line = input_line.rstrip("\n")
    
    args = []
    current_arg = []
    in_quotes = False
    has_content = False  # Track if we've started building an argument token

    for char in line:
        if in_quotes:
            if char == "'":
                in_quotes = False
                has_content = True  # Handles empty quotes '' ensuring a token exists
            else:
                current_arg.append(char)
                has_content = True
        else:
            if char == "'":
                in_quotes = True
                has_content = True
            elif char.isspace():
                if has_content:
                    args.append("".join(current_arg))
                    current_arg = []
                    has_content = False
            else:
                current_arg.append(char)
                has_content = True

    # Append the final argument if the line didn't end with a space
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

        # Use our custom state-machine parser instead of .strip().split()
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