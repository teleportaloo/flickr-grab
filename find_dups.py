#!/usr/bin/env python3

# Python script to find the duplicate flickr pictures in a set of folders under the root.
# It will list the duplicates at the end

import os
from down_sync_flickr_set import authenticate
import sys
from nested_json import get_dict_from_nested_json
from flickr_photo import FlickrPhoto


def show_urls(flickr, filenames):
    """
    Display Flickr URLs for a set of filenames.
    
    Args:
        flickr: FlickrAPI instance
        filenames: Set or list of filenames to look up
    """
    for filename in filenames:
        try:
            # Extract photo ID from filename (format: photoID_secret_size.jpg)
            photo_id = filename.split('.')[0].split('_')[0]
            
            # Get photo info from Flickr API
            response = flickr.photos.getInfo(photo_id=photo_id)
            photo_elem = response.find('photo')
            
            if photo_elem is not None:
                # Extract owner ID from the nested owner element
                owner_elem = photo_elem.find('owner')
                owner_id = owner_elem.get('nsid') if owner_elem is not None else None
                
                # Create FlickrPhoto object and use its methods to generate URLs
                photo = FlickrPhoto(photo_elem)
                web_url = photo.make_web_url(owner_id)
                image_url = photo.make_url()
                
                print(f"      {filename}: {web_url}")
                print(f"                 {image_url}")
            else:
                print(f"      {filename}: Could not retrieve photo info")
        except Exception as e:
            print(f"      {filename}: Error - {str(e)}")


def find_dups_with_flickr(flickr_keys, env):
    flickr = flickrapi.FlickrAPI(
            flickr_keys.get('flickr_key', flickr_keys.get('FLICKR_KEY')),
            flickr_keys.get('flickr_secret', flickr_keys.get('FLICKR_SECRET')),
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
    local_path = os.path.expanduser(env.get('path', env.get('PATH')) + '/')
    folders = os.listdir(local_path)
    set_of_dups = set() 
    check_folder = folders.pop(0)
    print("----- Checking for duplicates")
    while len(folders) > 0:
        print("      Checking folder " + check_folder)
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
                                print ("!!!!! Duplicate: %s in %s and %s" % (check_file, check_folder, other_folder))
                                set_of_dups.add(check_file) 
        check_folder = folders.pop(0)
    print("      Already checked " + check_folder)

    if len(set_of_dups) > 0:
        print()
        print("***** Final list of duplicates:")
        show_urls(flickr, set_of_dups)

    return len(set_of_dups)  

if __name__ == '__main__':
    main()
