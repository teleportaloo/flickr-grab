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
from termcolor import colored, cprint
from counters import counter_get_prefix
from counters import counter_get_threshold
from counters import CounterType
from counters import counter_add_up

def show_counts(title, counts, total, color0, color1, color2):
    cprint("----- " + title, "blue")
    for key in counts:
        value =counts[key]
        color = color2 
        if  value == 0:
            color = color0
        elif  value == 1:
            color = color1 
        cprint("      %-60s %6d %6.2f%%" % (key, int(value), (float(value) * 100.0) / float(total) ), color)

if __name__ == '__main__':
    config = sys.argv[1]
    cprint("----- Reading Nested JSON config files starting with "+config, "cyan")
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

        try:
            required_tags = i['required_tags']
        except:
            required_tags = list()

        counts = ifttt(webhook, *flickr_down_sync(
            flickr, 
            env,
            tags,
            i['folder'], 
            i['key'], 
            get_walker_type(i['type']),  
            i['fg'], 
            i['bg'],
            required_tags))
        counter_add_up(counts, totals)

    counts = ifttt(webhook, *find_dups_with_response(flickr, env))
    counter_add_up(counts, totals)


    total = int(totals["count"])
    if total == 0:
        total = 1

    # print(totals)

    # extract tags
    counts = list()
    other_counts = dict()

    for counter_type in CounterType:
        counts.append(dict())

    for key in totals:
        val = totals[key]
        found = False
        for counter_type in CounterType:
            if key.startswith(counter_get_prefix(counter_type)):
                if val >= counter_get_threshold(counter_type):
                    counts[counter_type][key] = val
                found = True
        if not found:
            other_counts[key] = val

    tags = counts[CounterType.TAG]

    for counter_type in CounterType:
        counts[counter_type] = dict(sorted(counts[counter_type].items(), key = lambda item: item[1]))
        show_counts(counter_get_prefix(counter_type),   counts[counter_type],    total, "cyan",   "cyan",   "yellow");

    show_counts("Totals", other_counts,  total, "green",  "cyan",   "cyan");
