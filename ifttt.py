#!/usr/bin/python3 

import urllib.request
from urllib import request
from urllib import parse
import json
from counters import counter_filter_all_prefixes

def ifttt(address, updated, data):
    if updated:
        if address != "":
            filtered = counter_filter_all_prefixes(data)
            print ("      IFTTT: " + str(filtered))
            msg = {"title"        : "Flickr Frame",
                   "message"      : filtered }
            jdata = json.dumps(msg)
            jdata = jdata.encode()
            req = request.Request(address, method="POST")
            req.add_header('Content-Type', 'application/json')
            response = request.urlopen(req, data=jdata)
    return data
