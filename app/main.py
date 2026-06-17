import os
import sys


def get_executable_path(command):
    """
    Searches the PATH environment variable for a matching executable.
    Returns the absolute path if found and executable, otherwise None.
    """
    path_env = os.environ.get("PATH")
    if not path_env:
        return None

    # Split PATH into individual directories.
    # POSIX uses ':', Windows uses ';'
    path_separator = ";" if os.name == "nt" else ":"
    directories = path_env.split(path_separator)

    for directory in directories:
        full_path = os.path.join(directory, command)
        
        # os.X_OK checks both if the file exists AND if it has execute permissions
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

        if command == "exit":
            sys.exit(0)

        elif command == "echo":
            output = " ".join(args)
            sys.stdout.write(f"{output}\n")
            sys.stdout.flush()

        elif command == "type":
            if args:
                target_command = args[0]
                
                # Step 1: Check if it's a shell builtin
                if target_command in BUILTINS:
                    sys.stdout.write(f"{target_command} is a shell builtin\n")
                
                # Step 2: Check if it's an executable file in the PATH
                else:
                    exec_path = get_executable_path(target_command)
                    if exec_path:
                        sys.stdout.write(f"{target_command} is {exec_path}\n")
                    else:
                        sys.stdout.write(f"{target_command}: not found\n")
            sys.stdout.flush()

        else:
            original_input = " ".join(components)
            sys.stdout.write(f"{original_input}: command not found\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()