#!/usr/bin/python3 

import urllib.request
from urllib import request
from urllib import parse
import json

def filter_out(data, exclude):
    dict2 = dict() 
    for key in data:
        include = True
        for item in exclude:
            if key.startswith(item):
                include = False
        if include:
                dict2[key] = data[key]
    return dict2

def ifttt(address, updated, data):
    if updated:
        if address != "":
            data = filter_out(data, ["tag:", "owner:"])
            print ("      IFTTT: " + str(data))
            jdata = json.dumps(data)
            jdata = jdata.encode()
            req = request.Request(address, method="POST")
            req.add_header('Content-Type', 'application/json')
            response = request.urlopen(req, data=jdata)
    return data
