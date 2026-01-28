#!/usr/bin/python3
# Downloads each album then searches for duplicates, giving the URLs for the dups
# for you to fix.
from down_sync_flickr_set import flickr_down_sync
from down_sync_flickr_set import WalkerType
from down_sync_flickr_set import authenticate
from down_sync_flickr_set import get_walker_type
from ifttt import ifttt
from find_dups import find_dups_with_response
from flickr_api_wrapper import FlickrAPI, SimpleCache
import sys
from nested_json import get_dict_from_nested_json
from termcolor import colored, cprint
from counters import counter_get_prefix
from counters import counter_get_threshold
from counters import CounterType
from counters import counter_add_up
from datetime import date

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


def is_today_between(start_md: str, end_md: str) -> bool:
    """Return True if today's month/day is between start_md and end_md inclusive.

    Both inputs are strings in the form "M/D" or "MM/DD" (e.g., "5/1", "12/31").
    Handles ranges that wrap across the end of the year (e.g., start "11/15" to end "2/10").
    """
    # Parse inputs
    def parse_md(md: str):
        parts = md.strip().split('/')
        if len(parts) != 2:
            raise ValueError(f"Invalid month/day string: {md!r}")
        m = int(parts[0])
        d = int(parts[1])
        if not (1 <= m <= 12):
            raise ValueError(f"Invalid month: {m}")
        if not (1 <= d <= 31):  # coarse check; exact day validity not required for ordinal comparison
            raise ValueError(f"Invalid day: {d}")
        return m, d

    today = date.today()
    this_year = today.year

    sm, sd = parse_md(start_md)
    em, ed = parse_md(end_md)

    # Represent dates as (month, day) tuples for lexicographic comparison
    start_tuple = (sm, sd)
    end_tuple = (em, ed)
    today_tuple = (today.month, today.day)

    # Decide wrapping: non-wrapping when (start_month, start_day) <= (end_month, end_day); otherwise it wraps across year-end
    if start_tuple <= end_tuple:
        # Normal (non-wrapping) range: start .. end within same year
        return start_tuple <= today_tuple <= end_tuple
    else:
        # Wrapping range: start .. 12/31 OR 1/1 .. end
        return today_tuple >= start_tuple or today_tuple <= end_tuple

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

    flickr = FlickrAPI(
        flickr_keys["FLICKR_KEY"], 
        flickr_keys["FLICKR_SECRET"], 
        cache=True)
    flickr.cache = SimpleCache(timeout=2400, max_entries=5000)
    authenticate(flickr)

    totals = dict()

    for i in albums:
        try:
            required_tags = i['required_tags']
        except:
            required_tags = list()
            
        start_day = i.get('start_day')
        end_day = i.get('end_day')
        
        if (start_day is not None) and (end_day is not None):
            in_season = is_today_between(start_day, end_day)
            cprint("===== " + colored(f"{i['name']} in season? {in_season}", "red"))
        else:
            cprint("===== " + colored(i['name'], "red"))
            in_season = True
            
        counts = ifttt(webhook, *flickr_down_sync(
            flickr, 
            env,
            tags,
            i['folder'],
            in_season,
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

