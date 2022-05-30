#!/usr/bin/python3
# Downloads each album then searches for duplicates, giving the URLs for the dups
# for you to fix.
from download_flickr_set import flickr_download
from download_flickr_set import WalkerType
from download_flickr_set import authenticate
from download_flickr_set import get_walker_type
from ifttt import ifttt
from find_dups import find_dups
import flickrapi
import sys
from nested_json import get_dict_from_nested_json

flickr_keys  = get_dict_from_nested_json(sys.argv[1],'flickr_keys')
albums       = get_dict_from_nested_json(sys.argv[1],'albums')
ifttt_hook   = get_dict_from_nested_json(sys.argv[1],'ifttt')
env          = get_dict_from_nested_json(sys.argv[1],'env')

flickr = flickrapi.FlickrAPI(
        flickr_keys["FLICKR_KEY"], 
        flickr_keys["FLICKR_SECRET"], 
        cache=True)
flickr.cache = flickrapi.SimpleCache(timeout=2400, max_entries=5000)
authenticate(flickr)

for i in albums:
    print("===== " + i['name'])
    ifttt(ifttt_hook["WEBHOOK"], *flickr_download(flickr, env, i['folder'], i['key'], get_walker_type(i['type']),  i['fg'], i['bg']))

duplicates = find_dups(flickr, env)
ifttt(ifttt_hook["WEBHOOK"], duplicates > 0, {"duplicates": duplicates})
