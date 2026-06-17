import sys


def main():
    while True:
        # 1. Print the prompt
        sys.stdout.write("$ ")
        sys.stdout.flush()

        # 2. Read the user's command
        input_line = sys.stdin.readline()

        # 3. Handle End-Of-File (EOF)
        if not input_line:
            break

        # 4. Clean the input (remove trailing '\n')
        command = input_line.strip()

        # 5. Check for built-in commands
        if command == "exit":
            sys.exit(0)  # Terminate the shell immediately with success code 0

        # 6. Fallback for unrecognized commands
        else:
            sys.stdout.write(f"{command}: command not found\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()