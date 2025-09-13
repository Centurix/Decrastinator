#!/usr/bin/env python3
from os import environ, path
from time import sleep
from evdev import InputDevice, categorize, ecodes
from dotenv import load_dotenv
from escpos.printer import Serial
from plankapy import Planka, PasswordAuth, Board, Card
import RPi.GPIO as GPIO
import board
import digitalio
from PIL import Image, ImageDraw, ImageFont
import adafruit_ssd1306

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
KEY_1 = "KEY_1"
KEY_2 = "KEY_2"
KEY_3 = "KEY_3"
KEY_Q = "KEY_Q"


"""
SOUNDS
"""
BEEP_PIN = 15


"""
GRAPHICS
"""
ADDRESS = 0x3C
IMAGE_MODE = "1" #  1 bit per pixel
WIDTH = 128
HEIGHT = 64
BORDER = 5
ZONE1_TOP = 0
ZONE1_BOTTOM = 15
ZONE2_TOP = 16
ZONE2_BOTTOM = 63
oled = None
image = None
draw = None


def create_display():
    return adafruit_ssd1306.SSD1306_I2C(
        WIDTH,
        HEIGHT,
        board.I2C(),
        addr=ADDRESS,
        reset=digitalio.DigitalInOut(board.D4)
    )

def clear_display(display):
    display.fill(0)

def clear_header(canvas: ImageDraw.Draw) -> None:
    canvas.rectangle((0, ZONE1_TOP, oled.width, ZONE1_BOTTOM), outline=None, fill=0)

def header_border(canvas: ImageDraw.Draw) -> None:
    canvas.rectangle((0, ZONE1_TOP, oled.width - 1, ZONE1_BOTTOM), outline=255, fill=None, width=1)    

def clear_body(canvas: ImageDraw.Draw) -> None:
    canvas.rectangle((0, ZONE2_TOP, oled.width, ZONE2_BOTTOM), outline=None, fill=0)

def body_border(canvas: ImageDraw.Draw) -> None:
    canvas.rectangle((0, ZONE2_TOP, oled.width - 1, ZONE2_BOTTOM), outline=255, fill=None, width=1)

def print_text(canvas: ImageDraw.Draw, x: int, y: int, text: str) -> None:
    font = ImageFont.load_default()
    bbox = font.getbbox(text)
    (font_width, font_height) = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(
        (x, y),
        text,
        font=font,
        fill=255,
    )

def print_status(canvas: ImageDraw.Draw, text: str) -> None:
    """
    Displays status text in zone 1
    """
    clear_header(canvas)
    header_border(canvas)
    print_text(canvas, 1, ZONE1_TOP + 2, text)

def print_body(canvas: ImageDraw.Draw, text: str) -> None:
    """
    Displays status text in zone 1
    """
    clear_body(canvas)
    body_border(canvas)
    print_text(canvas, 1, ZONE2_TOP + 2, text)


def beep():
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(BEEP_PIN, GPIO.OUT)
    GPIO.output(BEEP_PIN, True)
    sleep(.05)
    GPIO.output(BEEP_PIN, False)


def get_key():
    dev = InputDevice('/dev/input/event1')

    for event in dev.read_loop():
        if event.type == ecodes.EV_KEY:
            cat = categorize(event)
            if cat.keystate == cat.key_up:
                yield cat.keycode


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
    beep()
    print_status(draw, "Printing current ticket...")
    oled.image(image)
    oled.show()

    todo, doing, _, current_planka = get_boards()

    if len(doing.cards) == 0 and len(todo.cards) == 0:
        # Nothing to move! Tell the user!
        print_status(draw, "No cards to move!")
        oled.image(image)
        oled.show()
        return

    if len(doing.cards) == 0:
        # Move a card from todo
        print_status(draw, "Moving a card from todo to doing...")
        oled.image(image)
        oled.show()
        todo.cards[0].move(doing)

    print_status(draw, "Complete!")
    oled.image(image)
    oled.show()
    print_card(doing.cards[0], current_planka)


def complete_current_ticket() -> None:
    beep()
    print_status(draw, "Completing current ticket...")
    oled.image(image)
    oled.show()
    _, doing, done, _ = get_boards()

    if len(doing.cards) == 0:
        # Nothing to move! Tell the user!
        print_status(draw, "No card to complete!")
        oled.image(image)
        oled.show()
        return

    print_status(draw, "Moving a card from doing to done...")
    oled.image(image)
    oled.show()

    doing.cards[0].move(done)

    print(done.cards[0])
    beep()
    print_status(draw, "Complete!")
    oled.image(image)
    oled.show()


def reset_current_tickets() -> None:
    beep()
    print_status(draw, "Resetting current ticket...")
    oled.image(image)
    oled.show()
    todo, doing, _, _ = get_boards()

    if len(doing.cards) == 0:
        # Nothing to move! Tell the user!
        print_status(draw, "No cards to reset!")
        oled.image(image)
        oled.show()
        return

    # Move all cards from doing to todo
    print_status(draw, "Moving all cards from doing to todo...")
    oled.image(image)
    oled.show()
    for card in doing.cards:
        card.move(todo)

    print(todo.cards[0])
    beep()
    sleep(0.3)
    beep()
    print_status(draw, "Complete!")
    oled.image(image)
    oled.show()


def display_status(draw) -> None:
    """
    Show the current Planka tickets
    """
    # Fetch the first ticket in Doing
    _, doing, _, _ = get_boards()

    if len(doing.cards) == 0:
        # Nothing to move! Tell the user!
        print_body(draw, """
No current ticket
""")
        oled.image(image)
        oled.show()
        return

    if doing.cards[0].due_date:
        # Card with due date
        print_body(draw, f"""Current: {doing.cards[0].name}
{doing.cards[0].description}
{doing.cards[0].due_date.strftime('%Y-%m-%d @ %H:%M:%S')}
""")
        oled.image(image)
        oled.show()
    else:
        # Card with no due date
        print_body(draw, f"""Current: {doing.cards[0].name}
{doing.cards[0].description}
No due date
""")
        oled.image(image)
        oled.show()



def main() -> None:
    global draw
    print_status(draw, "Waiting for keypress...")
    display_status(draw)
    oled.image(image)
    oled.show()
    for inkey in get_key():
        if inkey == KEY_1:
            print_current_ticket()
        elif inkey == KEY_2:
            complete_current_ticket()
        elif inkey == KEY_3:
            reset_current_tickets()
        elif inkey.upper() == KEY_Q:
            exit()
        else:
            print_status(draw, f"Key {inkey} not recognised")
            oled.image(image)
            oled.show()
        print_status(draw, "Waiting for keypress...")
        display_status(draw)
        oled.image(image)
        oled.show()


if __name__ == "__main__":
    oled = create_display()
    clear_display(oled)
    image = Image.new(IMAGE_MODE, (oled.width, oled.height))
    draw = ImageDraw.Draw(image)

    main()
