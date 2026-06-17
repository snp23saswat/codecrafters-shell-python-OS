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

        # 4. Split the input line by whitespace into a list
        # e.g., "echo hello world\n" becomes ["echo", "hello", "world"]
        components = input_line.strip().split()

        # Guard against the user just pressing Enter (empty input)
        if not components:
            continue

        # 5. Extract the command name and its trailing arguments
        command = components[0]
        args = components[1:]

        # 6. Check for built-in commands
        if command == "exit":
            sys.exit(0)

        elif command == "echo":
            # Join all arguments back together with a single space
            output = " ".join(args)
            sys.stdout.write(f"{output}\n")
            sys.stdout.flush()

        # 7. Fallback for unrecognized commands
        else:
            # Reconstruct the typed string for the error message
            original_input = " ".join(components)
            sys.stdout.write(f"{original_input}: command not found\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()