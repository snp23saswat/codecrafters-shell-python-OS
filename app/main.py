import sys


def main():
    # 1. Print the prompt exactly as requested
    sys.stdout.write("$ ")
    
    # 2. CRITICAL: Force Python to output the buffer immediately
    sys.stdout.flush()

    # 3. Prevent the program from exiting immediately so the tester can read it
    # This reads a line of input (even if we don't process it yet)
    sys.stdin.readline()


if __name__ == "__main__":
    main()