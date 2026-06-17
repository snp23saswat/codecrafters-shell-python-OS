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

        # --- Redirection Parsing Layer ---
        redirect_stdout_file = None
        redirect_stderr_file = None
        file_mode = "w"  # Default file opening mode
        
        if len(components) >= 3:
            operator = components[-2]
            
            # 1> or > (Overwrite stdout)
            if operator in (">", "1>"):
                redirect_stdout_file = components[-1]
                components = components[:-2]
                file_mode = "w"
            
            # 1>> or >> (Append stdout)
            elif operator in (">>", "1>>"):
                redirect_stdout_file = components[-1]
                components = components[:-2]
                file_mode = "a"
            
            # 2> (Overwrite stderr)
            elif operator == "2>":
                redirect_stderr_file = components[-1]
                components = components[:-2]
                file_mode = "w"
                
            # 2>> (Append stderr)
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
                
                # Open with the matched mode ("w" or "a")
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