#!/usr/bin/python3 
# To be nice to flickr we wait between calls - this is the min time between calls
MIN_TIME = 6.0

import time
from termcolor import colored, cprint

last_checkpoint = 0

def pace_now(log):
    global last_checkpoint
    if last_checkpoint != 0:
        seconds = time.time() - last_checkpoint 
        if seconds < MIN_TIME:
            wait = MIN_TIME - seconds;
            if log:
                cprint("      Pacer: Waiting for %0.3f seconds" % (wait), "yellow")
            time.sleep(wait)
    elif log:
        cprint("      Pacer: Initialised for %0.3fs" % (MIN_TIME), "yellow")

    pace_set() 

def pace_set():
    global last_checkpoint
    last_checkpoint = time.time();

if __name__ == '__main__':
    pace_now(True)
    pace_now(True)
    pace_now(True)
