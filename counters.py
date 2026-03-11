#!/usr/bin/env python3
# This module is used to put counters into a dictionary, and to merge dictionaries of counters

from enum import IntEnum

class CounterType(IntEnum):
    TAG     = 0
    SHAPE   = 1
    OWNER   = 2
    PRIVACY = 3

counter_prefixes    = ["tag: ", "shape: ", "owner: ", "privacy: "]
counter_thresholds  = [ 3,       0 ,        0,         0 ]

def counter_get_prefix(counter_type):
    return counter_prefixes[counter_type]


def counter_get_threshold(counter_type):
    return counter_thresholds[counter_type]

def counter_add_up(dict1, dict2):
    for key in dict1:
        if (str(dict1[key]).isnumeric()):
            counter_add_to_key(dict2, key, dict1[key])
    return dict2

def counter_prefix(counter_type, name):
    return counter_prefixes[counter_type] + name

def counter_filter_all_prefixes(dict1):
    return counter_filter_prefixes(dict1, counter_prefixes)

def counter_filter_prefixes(dict1, prefixes):
    dict2 = dict()
    for key in dict1:
        keep = True 
        for prefix in prefixes:
            if key.startswith(prefix):
                keep = False
        if keep:
            dict2[key] = dict1[key]
    return dict2

def counter_filter(dict1, threashold):
    dict2 = dict()
    for key in dict1:
        if (int(dict1[key]) > threashold):
            dict2[key] = dict1[key]
    return dict2

def counter_add_to_key(dict1, key, val):
    if key in dict1:
        if (str(dict1[key]).isnumeric()):
            dict1[key] = dict1[key] + val
    else:
        dict1[key] = val

def counter_add_to_counter(dict1, counter_type, item, val):
    key = counter_prefix(counter_type, item)
    counter_add_to_key(dict1, key, val)
