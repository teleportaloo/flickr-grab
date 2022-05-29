#!/usr/bin/python3

from find_dups import find_dups
from ifttt import ifttt
from download_flickr_set import authenticate
import flickrapi
import sys
import json

def main():
    json_file = open(sys.argv[1])
    config = json.load(json_file)
    env = config["env"]

    flickr = flickrapi.FlickrAPI(env['FLICKR_KEY'], env['FLICKR_SECRET'],     cache=True)
    flickr.cache = flickrapi.SimpleCache(timeout=2400, max_entries=5000)
    authenticate(flickr)
    duplicates = find_dups(flickr, env)
    ifttt(env["WEBHOOK"], duplicates > 0, {"duplicates": duplicates})

if __name__ == '__main__':
    main()
