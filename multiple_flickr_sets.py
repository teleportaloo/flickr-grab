#!/usr/bin/python3
# Downloads each album then searches for duplicates, giving the URLs for the dups
# for you to fix.
from down_sync_flickr_set import flickr_down_sync
from down_sync_flickr_set import WalkerType
from down_sync_flickr_set import authenticate
from down_sync_flickr_set import get_walker_type
from ifttt import ifttt
from find_dups import find_dups_with_response
import flickrapi
import sys
from nested_json import get_dict_from_nested_json

config = sys.argv[1]
print("----- Reading Nested JSON config files")
flickr_keys  = get_dict_from_nested_json(config,'flickr_keys')
albums       = get_dict_from_nested_json(config,'albums')
ifttt_hook   = get_dict_from_nested_json(config,'ifttt')
webhook      = ifttt_hook["WEBHOOK"]
env          = get_dict_from_nested_json(config,'env')
tags         = get_dict_from_nested_json(config,'tags')

try:
    print("----- Name: %s" % env['NAME'])
except:
    print("----- Name: Unnamed")

print("----- Screen size %sx%s" % (str(env["WIDTH"]), str(env["HEIGHT"])))


flickr = flickrapi.FlickrAPI(
        flickr_keys["FLICKR_KEY"], 
        flickr_keys["FLICKR_SECRET"], 
        cache=True)
flickr.cache = flickrapi.SimpleCache(timeout=2400, max_entries=5000)
authenticate(flickr)


for i in albums:
    print("===== " + i['name'])
    ifttt(webhook, *flickr_down_sync(
        flickr, 
        env,
        tags,
        i['folder'], 
        i['key'], 
        get_walker_type(i['type']),  
        i['fg'], 
        i['bg']))

ifttt(webhook, *find_dups_with_response(flickr, env))
