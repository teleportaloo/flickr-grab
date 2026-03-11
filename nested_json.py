#!/usr/bin/env python3

# Gets JSON data that may be in nested files.
# They are nested to allow secrets to be in a different file
# An endless loop could occur... so it tries not to check files
# that were already checked.

import os
import sys
import json
from pathlib import Path

NEXT = "next"

def get_dict_from_nested_json(path, key):
    history = set()
    return get_dict_from_nested_json_with_history(path, key, history)

def get_dict_from_nested_json_with_history(path, key, history):
    # print("      Searching config " + path + " for key " + key)
    if path == None:
        return None

    fullPath = Path(os.path.expanduser(path)).absolute()
    # print("that's " + str(fullPath))
    if len(history) > 10:
        print("!!!!! Too many nested JSON files - that doesn't seem right")
        return None

    if fullPath in history:
        print("!!!!! Loop avoidance: " + str(fullPath) + " was already checked")
        return None

    history.add(fullPath)
    # print("history " + str(len(history)))

    json_file = open(fullPath)
    json_data = json.load(json_file)
    # print(json_data)
    result = None
    try:
        result = json_data[key]
        print("      Read config " + key + " from " + path)
    except:
        try:
            next_file = json_data[NEXT]
            # print(next_file)
            # print(type(next_file))
            if isinstance(next_file, str):
                # print("Trying " + next_file)
                return get_dict_from_nested_json_with_history(
                    next_file, key, history)
            elif isinstance(next_file, list):
                for i in next_file:
                    # print("Trying " + str(next_file))
                    result = get_dict_from_nested_json_with_history(
                        i, key, history)
                    if result != None:
                        return result
        except Exception as e:
            return None
    return result
