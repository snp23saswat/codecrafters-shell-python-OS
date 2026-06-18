import os
import io
import readline
import subprocess
import sys

# Define the set of recognized shell builtins
BUILTINS = ["exit", "echo", "type", "jobs", "pwd", "cd"]

# Track completion states across sequential TAB events
LAST_COMPLETION_TEXT = ""
TAB_COUNT = 0


def get_all_matches(text):
    """
    Scans both builtins and directories in PATH to find all executable matches
    starting with 'text'. Returns a sorted list of unique command names.
    """
    matches = set()

    for b in BUILTINS:
        if b.startswith(text):
            matches.add(b)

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


def get_longest_common_prefix(strings):
    """
    Returns the longest common prefix shared across a list of strings.
    """
    if not strings:
        return ""
    
    strings = sorted(strings)
    first, last = strings[0], strings[-1]
    
    i = 0
    while i < len(first) and i < len(last) and first[i] == last[i]:
        i += 1
        
    return first[:i]


def shell_completer(text, state):
    """
    Advanced Readline completer implementing Longest Common Prefix (LCP) 
    partial completions for multi-match scenarios.
    """
    global LAST_COMPLETION_TEXT, TAB_COUNT

    current_line = readline.get_line_buffer()
    
    if current_line != LAST_COMPLETION_TEXT:
        LAST_COMPLETION_TEXT = current_line
        TAB_COUNT = 0

    matches = get_all_matches(text)

    if len(matches) > 1:
        lcp = get_longest_common_prefix(matches)
        
        if len(lcp) > len(text):
            if state == 0:
                return lcp
            return None
        
        if state == 0:
            TAB_COUNT += 1
            if TAB_COUNT == 1:
                sys.stdout.write("\x07")
                sys.stdout.flush()
                return None
            elif TAB_COUNT >= 2:
                sys.stdout.write("\n" + "  ".join(matches) + "\n")
                sys.stdout.write(f"$ {current_line}")
                sys.stdout.flush()
                readline.redisplay()
                return None
        else:
            return None

    if state < len(matches):
        return matches[state] + " "
    else:
        return None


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


def reap_jobs(jobs_registry, stdout_target, print_all=False):
    """
    Checks the status of all registered background jobs.
    If a job has finished, prints its 'Done' status and removes it from the registry.
    If 'print_all' is True (for the jobs builtin), also prints 'Running' jobs.
    """
    all_jids = sorted(list(jobs_registry.keys()))
    jobs_to_remove = []
    
    for jid in all_jids:
        job = jobs_registry[jid]
        proc = job["process"]
        base_cmd = job["command"]
        
        # 1. Determine marker based on the current snapshot of jobs
        if jid == all_jids[-1]:
            marker = "+"
        elif len(all_jids) >= 2 and jid == all_jids[-2]:
            marker = "-"
        else:
            marker = " "
            
        # 2. Evaluate job status (Running vs Done)
        if proc.poll() is None:
            status = "Running"
            cmd_str = base_cmd + " &"
            if print_all:
                stdout_target.write(f"[{jid}]{marker}  {status:<24}{cmd_str}\n")
        else:
            status = "Done"
            cmd_str = base_cmd
            jobs_to_remove.append(jid)
            # We always print 'Done' jobs regardless of the 'print_all' flag
            stdout_target.write(f"[{jid}]{marker}  {status:<24}{cmd_str}\n")
            
    if print_all or jobs_to_remove:
        stdout_target.flush()
        
    # 3. Reap the completed jobs from the registry to shift markers for the next cycle
    for jid in jobs_to_remove:
        del jobs_registry[jid]


def execute_builtin(command, args, stdout_target, jobs_registry, file_handle=None):
    """
    Extracted logic to execute shell builtins uniformly in both standalone contexts and pipelines.
    """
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
    elif command == "jobs":
        reap_jobs(jobs_registry, stdout_target, print_all=True)
    elif command == "pwd":
        stdout_target.write(f"{os.getcwd()}\n")
        stdout_target.flush()
    elif command == "cd":
        if args:
            target_dir = args[0]
            
            # --- HOME DIRECTORY PARSING ---
            if target_dir == "~":
                target_dir = os.environ.get("HOME", "")
            elif target_dir.startswith("~/"):
                target_dir = os.path.join(os.environ.get("HOME", ""), target_dir[2:])
                
            try:
                os.chdir(target_dir)
            except FileNotFoundError:
                # The prompt tests expect the original input string to be printed in the error, 
                # so we format it with the literal args[0] rather than the evaluated target_dir path
                sys.stdout.write(f"cd: {args[0]}: No such file or directory\n")
                sys.stdout.flush()
            except NotADirectoryError:
                sys.stdout.write(f"cd: {args[0]}: Not a directory\n")
                sys.stdout.flush()


def main():
    # --- Readline Configuration ---
    readline.set_completer(shell_completer)
    readline.parse_and_bind("tab: complete")

    # State registry for background jobs
    jobs_registry = {}

    while True:
        # --- PRE-PROMPT REAPING ---
        reap_jobs(jobs_registry, sys.stdout, print_all=False)

        try:
            input_line = input("$ ")
        except EOFError:
            break

        components = parse_arguments(input_line)

        if not components:
            continue

        # --- Background Job Parsing Layer ---
        run_in_background = False
        if components[-1] == "&":
            run_in_background = True
            components.pop()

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

        file_handle = None
        active_redirect_file = redirect_stdout_file or redirect_stderr_file
        if active_redirect_file:
            try:
                parent_dir = os.path.dirname(active_redirect_file)
                if parent_dir:
                    os.makedirs(parent_dir, exist_ok=True)
                file_handle = open(active_redirect_file, file_mode)
            except Exception as e:
                sys.stderr.write(f"shell: redirection error: {e}\n")
                sys.stderr.flush()
                continue


        # --- MULTI-STAGE PIPELINE Execution ---
        if "|" in components:
            pipeline_cmds = []
            current_cmd = []
            for token in components:
                if token == "|":
                    pipeline_cmds.append(current_cmd)
                    current_cmd = []
                else:
                    current_cmd.append(token)
            if current_cmd:
                pipeline_cmds.append(current_cmd)

            processes = []
            prev_stdout = None
            prev_builtin_output = None

            for i, cmd_args in enumerate(pipeline_cmds):
                if not cmd_args:
                    continue
                
                cmd = cmd_args[0]
                is_last = (i == len(pipeline_cmds) - 1)
                
                if is_last:
                    out_target = file_handle if redirect_stdout_file else None
                    err_target = file_handle if redirect_stderr_file else None
                else:
                    out_target = subprocess.PIPE
                    err_target = None

                if cmd in BUILTINS:
                    if prev_stdout is not None:
                        prev_stdout.close()
                        prev_stdout = None
                    
                    prev_builtin_output = None
                    
                    if is_last:
                        out_stream = file_handle if redirect_stdout_file else sys.stdout
                        execute_builtin(cmd, cmd_args[1:], out_stream, jobs_registry, file_handle)
                    else:
                        captured = io.StringIO()
                        execute_builtin(cmd, cmd_args[1:], captured, jobs_registry, file_handle)
                        prev_builtin_output = captured.getvalue().encode()
                else:
                    exec_path = get_executable_path(cmd)
                    if exec_path:
                        try:
                            curr_stdin = None
                            if prev_builtin_output is not None:
                                curr_stdin = subprocess.PIPE
                            elif prev_stdout is not None:
                                curr_stdin = prev_stdout

                            p = subprocess.Popen(
                                cmd_args, 
                                executable=exec_path, 
                                stdin=curr_stdin, 
                                stdout=out_target, 
                                stderr=err_target
                            )
                            
                            if prev_builtin_output is not None:
                                p.stdin.write(prev_builtin_output)
                                p.stdin.close()
                                prev_builtin_output = None
                                
                            if prev_stdout is not None:
                                prev_stdout.close()
                                prev_stdout = None
                                
                            if not is_last:
                                prev_stdout = p.stdout
                                
                            processes.append(p)
                            
                        except Exception as e:
                            sys.stderr.write(f"shell: pipeline error: {e}\n")
                            sys.stderr.flush()
                            if prev_stdout is not None:
                                prev_stdout.close()
                                prev_stdout = None
                            prev_builtin_output = None
                    else:
                        original_input = " ".join(cmd_args)
                        sys.stdout.write(f"{original_input}: command not found\n")
                        sys.stdout.flush()
                        if prev_stdout is not None:
                            prev_stdout.close()
                            prev_stdout = None
                        prev_builtin_output = None

            if run_in_background and processes:
                job_id = 1
                while job_id in jobs_registry:
                    job_id += 1
                base_cmd = " ".join(components) 
                jobs_registry[job_id] = {
                    "process": processes[-1],
                    "command": base_cmd
                }
                sys.stdout.write(f"[{job_id}] {processes[-1].pid}\n")
                sys.stdout.flush()
            else:
                for p in processes:
                    p.wait()

            if file_handle:
                file_handle.close()
                
            continue

        command = components[0]
        args = components[1:]

        # --- Builtin Command Routing (Standalone) ---
        if command in BUILTINS:
            stdout_target = file_handle if redirect_stdout_file else sys.stdout
            execute_builtin(command, args, stdout_target, jobs_registry, file_handle)

        # --- External Program Routing (Standalone) ---
        else:
            exec_path = get_executable_path(command)
            
            if exec_path:
                try:
                    sub_stdout = file_handle if redirect_stdout_file else None
                    sub_stderr = file_handle if redirect_stderr_file else None
                    
                    if run_in_background:
                        process = subprocess.Popen(
                            [command] + args, 
                            executable=exec_path, 
                            stdout=sub_stdout, 
                            stderr=sub_stderr
                        )
                        
                        job_id = 1
                        while job_id in jobs_registry:
                            job_id += 1
                        
                        base_cmd = " ".join([command] + args)
                        jobs_registry[job_id] = {
                            "process": process,
                            "command": base_cmd
                        }
                        
                        sys.stdout.write(f"[{job_id}] {process.pid}\n")
                        sys.stdout.flush()
                    else:
                        subprocess.run(
                            [command] + args, 
                            executable=exec_path, 
                            stdout=sub_stdout, 
                            stderr=sub_stderr
                        )
                except Exception as e:
                    stderr_target = file_handle if redirect_stderr_file else sys.stderr
                    stderr_target.write(f"Error executing {command}: {e}\n")
                    stderr_target.flush()
            else:
                # Include the '&' token if we stripped it so 'command not found' echoes correctly
                operator_str = []
                if run_in_background: operator_str.append("&")
                if active_redirect_file: operator_str.extend([operator, active_redirect_file])
                
                original_input = " ".join(components + operator_str)
                stderr_target = file_handle if redirect_stderr_file else sys.stderr
                stderr_target.write(f"{original_input}: command not found\n")
                stderr_target.flush()

        if file_handle:
            file_handle.close()


if __name__ == "__main__":
    main()