#!/usr/bin/env python3
import os
import shlex
import subprocess
import sys

PROMPT = 'myshell> '

def run_command(cmd, background=False, stdin=None, stdout=None):
    if not cmd:
        return

    # Built-in: cd
    if cmd[0] == 'cd':
        path = cmd[1] if len(cmd) > 1 else os.path.expanduser('~')
        try:
            os.chdir(os.path.expanduser(path))
        except Exception as e:
            print(f'cd: {e}')
        return

    # Built-in: exit
    if cmd[0] == 'exit':
        raise SystemExit

    try:
        process = subprocess.Popen(cmd, stdin=stdin, stdout=stdout)
        if not background:
            process.wait()
        return process
    except FileNotFoundError:
        print(f'{cmd[0]}: command not found')
    except Exception as e:
        print(f'error: {e}')


def handle_redirection(tokens):
    input_file = None
    output_file = None
    append = False

    if '<' in tokens:
        i = tokens.index('<')
        input_file = tokens[i + 1]
        tokens = tokens[:i]

    if '>>' in tokens:
        i = tokens.index('>>')
        output_file = tokens[i + 1]
        append = True
        tokens = tokens[:i]

    elif '>' in tokens:
        i = tokens.index('>')
        output_file = tokens[i + 1]
        tokens = tokens[:i]

    return tokens, input_file, output_file, append


def execute_pipeline(commands, background=False):
    processes = []
    prev_pipe = None

    for i, cmd in enumerate(commands):
        tokens = shlex.split(cmd)
        tokens, input_file, output_file, append = handle_redirection(tokens)

        stdin = prev_pipe
        stdout = subprocess.PIPE

        # input redirection
        if i == 0 and input_file:
            stdin = open(input_file, 'r')

        # output redirection
        if i == len(commands) - 1:
            if output_file:
                mode = 'a' if append else 'w'
                stdout = open(output_file, mode)
            else:
                stdout = None

        process = subprocess.Popen(tokens, stdin=stdin, stdout=stdout)

        if prev_pipe:
            prev_pipe.close()

        if stdout == subprocess.PIPE:
            prev_pipe = process.stdout

        processes.append(process)

    if not background:
        for p in processes:
            p.wait()


def shell_loop():
    while True:
        try:
            line = input(PROMPT).strip()
            if not line:
                continue

            # Background execution
            background = line.endswith('&')
            if background:
                line = line[:-1].strip()

            # Split pipeline
            commands = line.split('|')

            # If single command, allow built-ins directly
            if len(commands) == 1:
                tokens = shlex.split(commands[0])
                tokens, input_file, output_file, append = handle_redirection(tokens)

                stdin = open(input_file, 'r') if input_file else None
                stdout = None

                if output_file:
                    mode = 'a' if append else 'w'
                    stdout = open(output_file, mode)

                run_command(tokens, background, stdin, stdout)
            else:
                execute_pipeline(commands, background)

        except KeyboardInterrupt:
            print()
        except EOFError:
            print("\nExiting shell...")
            break
        except SystemExit:
            print("Exiting shell...")
            break


if __name__ == "__main__":
    shell_loop()
