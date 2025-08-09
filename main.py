#!/usr/bin/env python3
from os import environ, path
from readchar import readkey
from dotenv import load_dotenv
from escpos.printer import Serial
from plankapy import Planka, PasswordAuth, Board, Card
"""
Decrastinator
=============

Monitor 3 keys:

* If Doing list is empty, move ticket from Todo to Doing
* If there is a ticket in Doing, move it to Done
* If there are tickets in the Doing list, move them to Todo

Pressing 1 always prints the ticket in Doing

Feedback for 2 and 3 are beeps

Fill out the .env.example and rename it to .env
"""


load_dotenv()


"""
Map the tiny keyboard to the keypad numbers 1-3
"""
KEY_1 = "\x1b[6~"
KEY_2 = "\x1b[B"
KEY_3 = "\x1b[F"


def get_boards() -> tuple[Board, Board, Board, Planka]:
    current_planka = Planka(
        url=environ.get("PLANKA_URL", "https://kanban.maxtux.io"),
        auth=PasswordAuth(
            username_or_email=environ.get("PLANKA_USERNAME"),
            password=environ.get("PLANKA_PASSWORD")
        )
    )
    project = current_planka.projects.filter_where(id=environ.get("PLANKA_PROJECT_ID"))[0]
    board = project.boards.filter_where(id=environ.get("PLANKA_BOARD"))[0]
    todo = board.lists.filter_where(name=environ.get("PLANKA_PROJECT_TODO"))[0]
    doing = board.lists.filter_where(name=environ.get("PLANKA_PROJECT_DOING"))[0]
    done = board.lists.filter_where(name=environ.get("PLANKA_PROJECT_DONE"))[0]

    return todo, doing, done, current_planka


def print_card(card: Card, current_planka: Planka) -> None:
    printer = Serial(
        profile="P822D",
        devfile='/dev/ttyACM0',
        baudrate=115000,
        bytesize=8,
        parity='N',
        stopbits=1,
        timeout=1.00,
        dsrdtr=True
    )

    printer.set(double_height=True)
    printer.textln(card.name)
    printer.set(normal_textsize=True)
    if len(card.labels) > 0:
        printer.text("Labels: ")
        for label in card.labels:
            printer.set(invert=True)
            printer.text(label.name)
            printer.set(invert=False)
            printer.text(" ")
        printer.ln()
    if card.description:
        printer.textln(card.description)  # <- Markdown, convert
    if card.due_date:
        printer.textln(f"Due Date: {card.due_date.strftime('%Y-%m-%d @ %H:%M:%S')}")  # <- datetime
    if card.stopwatch.startedAt:
        printer.textln(f"Stopwatch started: {card.stopwatch.startedAt}")
    if len(card.comments) > 0:
        printer.set(double_height=True, invert=True)
        printer.textln("COMMENTS")
        printer.set(normal_textsize=True, invert=False)
        for comment in card.comments:
            printer.textln(comment.data.get("text", ""))
    if len(card.tasks) > 0:
        printer.set(double_height=True, invert=True)
        printer.textln("TASKS")
        printer.set(normal_textsize=True, invert=False)
        for task in card.tasks:
            printer.textln(task.name)

    printer.set(double_height=True)
    printer.textln("CARD LINK:")
    printer.set(normal_textsize=True)
    printer.qr(f"{environ.get('PLANKA_URL')}/cards/{card.id}", size=8, center=True)

    printer.cut()


def print_current_ticket() -> None:
    """
    Return the ticket at the top of doing, or move the first todo if there are none
    """
    print("Printing current ticket...")
    todo, doing, _, current_planka = get_boards()

    if len(doing.cards) == 0 and len(todo.cards) == 0:
        # Nothing to move! Tell the user!
        print("No cards to move!")
        return

    if len(doing.cards) == 0:
        # Move a card from todo
        print("Moving a card from todo to doing...")
        todo.cards[0].move(doing)

    print_card(doing.cards[0], current_planka)


def complete_current_ticket() -> None:
    print("Completing current ticket...")
    _, doing, done, _ = get_boards()

    if len(doing.cards) == 0:
        # Nothing to move! Tell the user!
        print("No card to complete!")
        return

    print("Moving a card from doing to done...")
    doing.cards[0].move(done)

    print(done.cards[0])


def reset_current_tickets() -> None:
    print("Resetting current ticket...")
    todo, doing, _, _ = get_boards()

    if len(doing.cards) == 0:
        # Nothing to move! Tell the user!
        print("No cards to reset!")
        return

    # Move all cards from doing to todo
    print("Moving all cards from doing to todo...")
    for card in doing.cards:
        card.move(todo)

    print(todo.cards[0])


def main() -> None:
    while True:
        inkey = readkey()
        if inkey == KEY_1:
            print_current_ticket()
        if inkey == KEY_2:
            complete_current_ticket()
        if inkey == KEY_3:
            reset_current_tickets()
        if inkey.lower() == "q":
            exit()


if __name__ == "__main__":
    main()
