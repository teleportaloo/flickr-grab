#!/usr/bin/python3 

import urllib.request
from urllib import request
from urllib import parse
import json

def ifttt(address, updated, data):
    if updated:
        if address != "":
            print ("      IFTTT: " + str(data))
            data = json.dumps(data)
            data = data.encode()
            req = request.Request(address, method="POST")
            req.add_header('Content-Type', 'application/json')
            response = request.urlopen(req, data=data)
