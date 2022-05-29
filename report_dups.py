#!/usr/bin/python3

from find_dups import find_dups
from ifttt import ifttt
from download_flickr_set import authenticate
import flickrapi
import sys
from nested_json import get_dict_from_nested_json

def main():
    env = get_dict_from_nested_json(sys.argv[1], 'env')

    flickr = flickrapi.FlickrAPI(env['FLICKR_KEY'], env['FLICKR_SECRET'],     cache=True)
    flickr.cache = flickrapi.SimpleCache(timeout=2400, max_entries=5000)
    authenticate(flickr)
    duplicates = find_dups(flickr, env)
    ifttt(env["WEBHOOK"], duplicates > 0, {"duplicates": duplicates})

if __name__ == '__main__':
    main()
