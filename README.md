Decrastinator
=

Python script that brings three things together:

1. Small 3 key keyboard
2. A receipt printer
3. Planka kanban

Based on [this acticle](https://www.laurieherault.com/articles/a-thermal-receipt-printer-cured-my-procrastination) which uses a receipt printer to print tasks to do that you can then whack on a big spike when they're done.

This script reads input from the mini keyboard, checks Planka's "Doing" list and prints out the current ticket.

If there's nothing in Doing, then it takes the top one from the "Todo" list and moves it to "Doing"

The second button moves the top "Doing" ticket to the "Done" list

The third button resets the "Doing" ticket to the "Todo" list again

This script is designed to run on a Raspberry Pi Zero 2 W which connects to the mini keyboard and the printer. Makes it a whole unit.

[Video of it in action](https://youtu.be/Vpm1Y3gxo6Q?si=V4-WHp2PrWcyJMT-)
