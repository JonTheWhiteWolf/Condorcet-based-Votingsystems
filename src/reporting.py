"""
reporting.py
============

What it does:
    Small helpers that print a program header, numbered report sections and
    findings in the same layout in every analysis script.

Why it is needed:
    Every script of this project (comparedata.py, analyzedata_n4.py,
    families.py, ...) prints results. Without a common layout a reader cannot
    tell what a table means or why it was computed. With these helpers every
    output answers the same three questions:
        What does the program do?  Why is it needed?  What do we hope to learn?
    and every table is introduced by "Question / Why / How to read".

What we hope to learn:
    Nothing by itself. This module only formats text.

Inputs:
    Plain strings.

Outputs:
    Text on the screen (standard output).

How to run:
    This module is imported by the other scripts. Running it directly prints
    a short demonstration:  python reporting.py
"""

import textwrap

LINE_WIDTH = 78


def _print_labelled(label, text, width_of_label=14):
    """
    Purpose:
        Print "label  text" and indent continuation lines under the text.

    Inputs:
        label: Short heading such as "Question:".
        text: The sentence(s) to print after the label.
        width_of_label: Width reserved for the label column.

    Returns:
        Nothing (prints to the screen).
    """
    prefix = f"{label:<{width_of_label}}"
    print(textwrap.fill(
        text,
        width=LINE_WIDTH,
        initial_indent=prefix,
        subsequent_indent=" " * width_of_label,
    ))


def print_program_header(title, what, why, goal):
    """
    Purpose:
        Print the banner at the start of a program. It answers the three
        basic questions about the program.

    Inputs:
        title: Name of the program (for example "families.py").
        what: What the program does, in one or two sentences.
        why: Why the program is needed for the thesis.
        goal: Which insight we hope to gain from its output.

    Returns:
        Nothing (prints to the screen).
    """
    print("=" * LINE_WIDTH)
    print(title)
    print("=" * LINE_WIDTH)
    _print_labelled("What it does:", what)
    _print_labelled("Why needed:", why)
    _print_labelled("Goal:", goal)


def print_section(number, title, question, why, how_to_read):
    """
    Purpose:
        Print the heading above one table or list of results.

    Inputs:
        number: Running number of the section (1, 2, 3, ...).
        title: Short name of the section.
        question: The question this section answers.
        why: Why this question matters for the thesis.
        how_to_read: How to read the numbers below the heading.

    Returns:
        Nothing (prints to the screen).
    """
    print("\n" + "=" * LINE_WIDTH)
    print(f"{number}. {title}")
    print("=" * LINE_WIDTH)
    _print_labelled("Question:", question)
    _print_labelled("Why:", why)
    _print_labelled("How to read:", how_to_read)
    print()


def print_finding(text):
    """
    Purpose:
        Print the one-sentence result under a table.

    Inputs:
        text: The result in plain words, including the key numbers.

    Returns:
        Nothing (prints to the screen).
    """
    print()
    print(textwrap.fill(
        text,
        width=LINE_WIDTH,
        initial_indent="-> Finding: ",
        subsequent_indent="              ",
    ))


if __name__ == "__main__":
    print_program_header(
        "reporting.py (demonstration)",
        "Prints headers, sections and findings in a fixed layout.",
        "All scripts then explain their own output in the same way.",
        "A reader can understand every table without reading the code.",
    )
    print_section(
        1, "Example section",
        "How many cases are there?",
        "The count is the denominator for all later percentages.",
        "One number per row = number of cases.",
    )
    print("720")
    print_finding("There are 720 cases.")
