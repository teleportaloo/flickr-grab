#!/usr/bin/python3

# Gets JSON data that may be in nested files.
# They are nested to allow secrets to be in a different file
# An endless loop could occur... this is very simple

# import os
import sys
import json

NEXT = "next"

def get_dict_from_nested_json(path, key):
    if path == None:
        return None

    json_file = open(path)
    json_data = json.load(json_file)
    try:
        result = json_data[key]
    except:
        next_file = json_data[NEXT]
        return get_dict_from_nested_json(next_file, key)
    
    return result
