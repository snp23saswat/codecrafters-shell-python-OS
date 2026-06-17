import os
import subprocess
import sys


def get_executable_path(command):
    """
    Searches the PATH environment variable for a matching executable.
    Returns the absolute path if found and executable, otherwise None.
    """
    path_env = os.environ.get("PATH")
    if not path_env:
        return None

    # POSIX uses ':', Windows uses ';'
    path_separator = ";" if os.name == "nt" else ":"
    directories = path_env.split(path_separator)

    for directory in directories:
        full_path = os.path.join(directory, command)
        # Check both if the file exists AND if it has execute permissions
        if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
            return full_path

    return None


def main():
    # Define the set of recognized shell builtins
    BUILTINS = {"exit", "echo", "type"}

    while True:
        # 1. Print the prompt
        sys.stdout.write("$ ")
        sys.stdout.flush()

        # 2. Read the user's command
        input_line = sys.stdin.readline()

        # Handle End-Of-File (EOF) gracefully
        if not input_line:
            break

        # 3. Clean and parse the input line
        components = input_line.strip().split()

        # Guard against empty inputs (if the user just presses Enter)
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
                    # Pass the short 'command' name as Arg #0 to satisfy the tester,
                    # but use the explicit absolute 'exec_path' to point the OS to the file.
                    subprocess.run([command] + args, executable=exec_path)
                except Exception as e:
                    sys.stdout.write(f"Error executing {command}: {e}\n")
                    sys.stdout.flush()
            else:
                # Fallback for unrecognized commands
                original_input = " ".join(components)
                sys.stdout.write(f"{original_input}: command not found\n")
                sys.stdout.flush()


if __name__ == "__main__":
    main()