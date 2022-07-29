#!/usr/bin/python3
# Downloads each album then searches for duplicates, giving the URLs for the dups
# for you to fix.
from down_sync_flickr_set import flickr_down_sync
from down_sync_flickr_set import WalkerType
from down_sync_flickr_set import authenticate
from down_sync_flickr_set import get_walker_type
from down_sync_flickr_set import add_up
from ifttt import ifttt
from find_dups import find_dups_with_response
import flickrapi
import sys
from nested_json import get_dict_from_nested_json
from termcolor import colored, cprint


if __name__ == '__main__':
    config = sys.argv[1]
    cprint("----- Reading Nested JSON config files", "cyan")
    env          = get_dict_from_nested_json(config,'env')

    try:
        cprint("----- Name: %s" % env['NAME'], "blue")
    except:
        cprint("----- Name: Unnamed", "blue")

    cprint("----- Screen size %sx%s" % (str(env["WIDTH"]), str(env["HEIGHT"])), "cyan")

    flickr_keys  = get_dict_from_nested_json(config,'flickr_keys')
    albums       = get_dict_from_nested_json(config,'albums')
    ifttt_hook   = get_dict_from_nested_json(config,'ifttt')
    webhook      = ifttt_hook["WEBHOOK"]
    tags         = get_dict_from_nested_json(config,'tags')

    flickr = flickrapi.FlickrAPI(
        flickr_keys["FLICKR_KEY"], 
        flickr_keys["FLICKR_SECRET"], 
        cache=True)
    flickr.cache = flickrapi.SimpleCache(timeout=2400, max_entries=5000)
    authenticate(flickr)

    totals = dict()

    for i in albums:
        cprint("===== " + colored(i['name'], "red"))
        counts = ifttt(webhook, *flickr_down_sync(
            flickr, 
            env,
            tags,
            i['folder'], 
            i['key'], 
            get_walker_type(i['type']),  
            i['fg'], 
            i['bg']))
        add_up(counts, totals)

    counts = ifttt(webhook, *find_dups_with_response(flickr, env))
    add_up(counts, totals)

    print("----- Totals:")

    total = int(totals["count"])
    if total == 0:
        total = 1

    totals = dict(sorted(totals.items(), key = lambda item: item[1]))

    for key in totals:
        color = "cyan"
        if "tag:" in key:
            color = "yellow"
        cprint("      %-45s %6d %6.2f%%" % (key, int(totals[key]), (float(totals[key]) * 100.0) / float(total) ), color)


