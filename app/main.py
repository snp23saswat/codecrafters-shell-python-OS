import sys


def main():
    # 1. Define the set of recognized shell builtins
    # Note: 'type' itself must be included in this set!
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

        # 2. Implement the 'type' builtin logic
        elif command == "type":
            if args:
                target_command = args[0]
                if target_command in BUILTINS:
                    sys.stdout.write(f"{target_command} is a shell builtin\n")
                else:
                    sys.stdout.write(f"{target_command}: not found\n")
            sys.stdout.flush()

        else:
            original_input = " ".join(components)
            sys.stdout.write(f"{original_input}: command not found\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()