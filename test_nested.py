#!/usr/bin/env python3
from nested_json import get_dict_from_nested_json

print("Testing...")
flickr_keys  = get_dict_from_nested_json("test_loop.json" ,'flickr_keys')
print("Done")
