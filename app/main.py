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

        components = input_line.strip().split()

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
            # Check if the command is a valid executable path
            exec_path = get_executable_path(command)
            
            if exec_path:
                try:
                    # Execute the program, passing its path as Arg #0, followed by user args.
                    # subprocess.run handles execution blocking and inherits stdout/stderr streams.
                    subprocess.run([exec_path] + args)
                except Exception as e:
                    sys.stdout.write(f"Error executing {command}: {e}\n")
                    sys.stdout.flush()
            else:
                # Fallback if neither a builtin nor an executable is found
                original_input = " ".join(components)
                sys.stdout.write(f"{original_input}: command not found\n")
                sys.stdout.flush()


if __name__ == "__main__":
    main()