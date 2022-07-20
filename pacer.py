#!/usr/bin/python3 
# To be nice to flickr we wait between calls - this is the min time between calls
MIN_TIME = 1.0

import time;

last_checkpoint = 0

def pace_now(log):
    global last_checkpoint
    if last_checkpoint != 0:
        seconds = time.time() - last_checkpoint 
        if seconds < MIN_TIME:
            wait = MIN_TIME - seconds;
            if log:
                print("      Pacer: Waiting for %0.3f seconds" % (wait))
            time.sleep(wait)
    elif log:
        print("      Pacer: Initialised for %0.3fs" % (MIN_TIME))

    pace_set() 

def pace_set():
    global last_checkpoint
    last_checkpoint = time.time();

if __name__ == '__main__':
    pace_now(True)
    pace_now(True)
    pace_now(True)
