from time import sleep
import RPi.GPIO as GPIO


BEEP_PIN = 15

def beep():
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(BEEP_PIN, GPIO.OUT)
    GPIO.output(BEEP_PIN, True)
    sleep(.05)
    GPIO.output(BEEP_PIN, False)


beep()
