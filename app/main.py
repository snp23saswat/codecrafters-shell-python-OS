import sys


def main():
    while True:
        # 1. Print the prompt
        sys.stdout.write("$ ")
        sys.stdout.flush()

        # 2. Read the user's command
        input_line = sys.stdin.readline()

        # 3. CRITICAL: Handle End-Of-File (EOF)
        # If the test runner closes the input stream, readline() returns an empty string.
        # Without this check, your code will loop infinitely and time out.
        if not input_line:
            break

        # 4. Clean the input (remove trailing '\n')
        command = input_line.strip()

        # 5. Print the required error message
        sys.stdout.write(f"{command}: command not found\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()