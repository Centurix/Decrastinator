import board
import digitalio
from PIL import Image, ImageDraw, ImageFont
import adafruit_ssd1306
"""
Screen has a 1 line gap between yellow and blue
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

oled = create_display()

# Clear the screen
clear_display(oled)

image = Image.new(IMAGE_MODE, (oled.width, oled.height))
draw = ImageDraw.Draw(image)

# Display stuff
print_status(draw, "FETCHING 1,2,3,4")
print_body(draw, """Hello mum!
Line 2
Line 3""")

oled.image(image)
oled.show()
