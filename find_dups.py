#!/usr/bin/python3

# Python script to find the duplicate flickr pictures in a set of folders under the root.
# It will list the duplicates at the end

import flickrapi
import os
from down_sync_flickr_set import authenticate
from down_sync_flickr_set import dump
from pacer import pace_now
import sys
from nested_json import get_dict_from_nested_json

def find_dups_with_flickr(flickr_keys, env):
    flickr = flickrapi.FlickrAPI(
            flickr_keys['FLICKR_KEY'], 
            flickr_keys['FLICKR_SECRET'], 
            cache=True)
    flickr.cache = flickrapi.SimpleCache(timeout=800, max_entries=500)
    authenticate(flickr)
    return find_dups(flickr, env)


def main():
    flickr_keys = get_dict_from_nested_json(sys.argv[1], "flickr_keys")
    env         = get_dict_from_nested_json(sys.argv[1], "env")
    return find_dups_with_flickr(flickr_keys, env)

def find_dups_with_response(flickr, env):
    found = find_dups(flickr, env)
    data = { "duplicates" : found }
    return (found > 0), data 
    

def find_dups(flickr, env):
    local_path = env['PATH'] 
    folders = os.listdir(local_path)
    set_of_dups= set() 
    check_folder = folders.pop(0)
    print("Checking for duplicates")
    while len(folders) > 0:
        print("Checking folder " + check_folder)
        folder_path = local_path + check_folder
        if os.path.isdir(folder_path):
            check_files = os.listdir(folder_path)
            for check_file in check_files:
                # print("Checking file " + check_file)
                for other_folder in folders:
                    # print("... in " + other_folder)
                    other_folder_path = local_path + other_folder
                    if os.path.isdir(other_folder_path):
                        other_folder_files = os.listdir(other_folder_path)
                        for other_file in other_folder_files:
                            if other_file == check_file:
                                print ("Duplicate: %s in %s and %s" % (check_file, check_folder, other_folder))
                                set_of_dups.add(check_file) 
        check_folder = folders.pop(0)
    print("Already checked " + check_folder)

    if len(set_of_dups) > 0:
        print()
        print("Final list of duplicates:")
        for item in set_of_dups:
            split = item.split('_')
            pace_now(False)
            info = flickr.photos.getInfo(photo_id = split[0], secret = split[1])
            photo = next(iter(info.findall('photo')))
            urls = next(iter(photo.findall('urls')))
            url = next(iter(urls.findall('url')))
            print(url.text)

    return len(set_of_dups)  


if __name__ == '__main__':
    main()
