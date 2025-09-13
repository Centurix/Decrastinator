#!/usr/bin/env python3
from evdev import InputDevice, categorize, ecodes

def get_key():
    dev = InputDevice('/dev/input/event1')

    for event in dev.read_loop():
        if event.type == ecodes.EV_KEY:
            cat = categorize(event)
            if cat.keystate == cat.key_up:
                yield cat.keycode


for key in get_key():
    print("Waiting...")
    print(key)


"""
'event', 
'key_down', 
'key_hold', 
'key_up', 
'keycode', 
'keystate', 
'scancode']
"""