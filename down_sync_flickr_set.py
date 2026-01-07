#!/usr/bin/python3 
# Parameters:
#      folder
#      key (either set_id, gallery_id, tags or user_id) 
#      gallery|set|tag|faves
#      text_col color
#      box_col color
# First time this is run it will need to authorise with Flickr
# Example command line:
# down_sync_flickr_set myset 67627627616 set
# down_sync_flickr_set snowtag snow tag 

# It will delete pictures not found in the set or gallery

import flickrapi
import urllib.request
from urllib import request
from urllib import parse
import os
import re 
import sys
import string
import time
import math
from os.path import exists
from PIL import Image
from PIL import ImageDraw
from PIL import ImageFont
from PIL import ImageOps
from enum import Enum
from pacer import pace_now
from pacer import pace_set
from termcolor import colored
from counters import counter_add_up
from counters import counter_add_to_counter
from counters import CounterType
import json


EXTRAS              = "media,tags,last_update,date_taken,count_faves"
EXTRAS_WITH_OWNER   = "media,tags,last_update,date_taken,owner_name,count_faves"
PER_PAGE            = 500
MEDIA               = "photos"

local_env = None 
unwanted_sizes = { "Original", "Square", "Large Square", "Thumbnail", "Unknown" }

class WalkerType(Enum):
    SET = 0
    GALLERY = 1
    TAG = 2
    FAVES = 3

def make_url(photo):
    # url_template = "http://farm{farm-id}.staticflickr.com/
    #                 {server-id}/{id}_{secret}_[mstzb].jpg"
    photo['filename'] = "{id}_{secret}_b.jpg".format(**photo)
    url = "http://farm{farm}.staticflickr.com/{server}/{filename}".format(**photo)
    return url, photo['filename']

def dump(text, obj):
  for attr in dir(obj):
    print(fmt_important(f"{text} obj.{attr} = {getattr(obj, attr)}"))

def filter_photos(walker):
    filtered = list();
    for photo in walker:
        if photo.attrib["media"] == 'photo':
            filtered.insert(0, photo)
    return filtered

def get_walker(walker_type, flickr, key):
    if walker_type == WalkerType.GALLERY:
        flickr_walker = flickr.data_walker(flickr.galleries_getPhotos, 
                gallery_id=key, 
                per_page=PER_PAGE, 
                extras=EXTRAS_WITH_OWNER)
        # We have to filter out videos
        walker = filter_photos(flickr_walker)
    elif walker_type == WalkerType.SET:
        walker = flickr.walk_set(key, 
                per_page=PER_PAGE, 
                media=MEDIA,
                extras=EXTRAS)
    elif walker_type == WalkerType.TAG:
        walker = flickr.walk(user_id = 'me', 
                tags = key, 
                per_page=PER_PAGE, 
                media=MEDIA,
                extras=EXTRAS)
    elif walker_type == WalkerType.FAVES:
        flickr_walker = flickr.data_walker(flickr.favorites_getList, 
                user_id = key,  
                per_page=PER_PAGE, 
                extras=EXTRAS_WITH_OWNER)
        # We have to filter out videos
        walker = filter_photos(flickr_walker)

    return walker

def fmt_important(text):
    return colored(text, "red")

def fmt_ok(text):
    return colored(text, "green")

def fmt_title(text):
    return colored(text, "blue")

def fmt_info(text):
    return colored(text, "cyan")

def fmt_file(text):
    return colored(text, "yellow")

def fmt_warn(text):
    return colored(text, "magenta")   

def getsize(font, text):
    left, top, right, bottom = font.getbbox(text)
    return right - left, bottom - top

def truncate_text(text, font, width):
    truncated = text

    w,h = getsize(font, truncated)

    elipsis = ""
    # print(truncated)
    keepgoing = True
    while truncated != ' ' and truncated != '' and w > width and keepgoing:
        elipsis = "..."
        remove_last_word = truncated.rsplit(' ', 1)[0]
        if remove_last_word == truncated:
            keepgoing = False
        truncated = remove_last_word
        # print(truncated)
        w,h = getsize(font, truncated + elipsis)
    return truncated + elipsis

def updated_since_download(path, photo):
    update_time = float(photo.attrib['lastupdate'])
    file_update = os.path.getmtime(path)
    return (file_update < update_time) and (update_time - file_update) > 5 
    # return update_time_on_file(path, update_time)

def update_time_on_file(path, update_time):
    file_update = os.path.getmtime(path)

    if file_update > update_time:
        stinfo = os.stat (path)
        os.utime(path, (stinfo.st_atime, update_time))
        return False
    elif file_update == update_time:
        return False

    return True

def size_log(str):
    # print(str)
    return

def get_or_default(d, key, default):
    if key in d:
        return d[key]
    # print(fmt_warn(f" ---> Warning: key '{key}' missing, using default={default!r}"))
    return default

def owner_name(photo, by_tags, tags):
    ownerName = ""
    try:
        ownerName = photo.attrib['ownername']
    except:
        if by_tags != None:
            for tag, text in by_tags.items():
                if tag in tags:
                    ownerName = text 

    if ownerName == "" and by_tags != None:
        try:
            ownerName = by_tags["default"]
        except:
            ownerName = "" 

    if ownerName == None:
        ownerName = ""

    return ownerName
    
def default_attrib(env, item, default):
    try:
        result = env[item]
    except:
        result = default
    return result

def resize_canvas(img, w, h):
    old_width, old_height = img.size

    # Center the image
    x1 = int(math.floor((w - old_width) / 2))
    y1 = int(math.floor((h - old_height) / 2))
    print(fmt_info(f"      Offsets {x1} {y1}")) 

    mode = img.mode
    if len(mode) == 1:  # L, 1
        new_background = (0)
    if len(mode) == 3:  # RGB
        new_background = (0, 0, 0)
    if len(mode) == 4:  # RGBA, CMYK
        new_background = (0, 0, 0, 255)

    newImage = Image.new(mode, (w, h), new_background)
    newImage.paste(img, (x1, y1, x1 + old_width, y1 + old_height))
    return newImage
    

def download_photo_scale(flickr, counters, tag_actions, ownerName, path, folder, photo, text_col, box_col):
    # Get the various sizes available on Flickr and get the size that just
    # bigger than the screen but not too big
    title = photo.attrib['title']
    if title == "":
        title = "Untitled"

    tags = photo.attrib['tags']

        
    prefix_tags = None
    year_tags   = None

    if tag_actions != None:
        try:
            prefix_tags = tag_actions['prefix']  
            year_tags   = tag_actions['year']
        except:
            print(fmt_important("Not all tag actions available"))

    if prefix_tags != None:
        # print("hello")
        # print(prefix_tags)
        for tag, prefix in prefix_tags.items():
            if tag in tags:
                if title.find(tag) == -1:
                    title = prefix + title

    pace_now(True)
    try:
        sizesResponse = flickr.photos.getSizes(photo_id = photo.attrib['id'], 
                secret = photo.attrib['secret'])
    except:
        pace_set()
        print(fmt_important("!!!!! Error getting sizes, will try once more"))
        pace_now(False)
        pace_now(False)

        sizesResponse = flickr.photos.getSizes(photo_id = photo.attrib['id'], 
                secret = photo.attrib['secret'])
         
    pace_set()
    top = sizesResponse.findall('sizes')
    scale = 1.0
    width = 0
    height = 0
    foundSize = None
    foundLabel = None
    foundW = 0
    foundH = 0
    scaled = 0

    SW = local_env['WIDTH']
    SH = local_env['HEIGHT']

    for sizes in top:
        for size in sizes:

            use = False
            if size.attrib != None:
                h = int(get_or_default(size.attrib,'height', 1))
                w = int(get_or_default(size.attrib, 'width', 1))
                label = get_or_default(size.attrib,'label', "Unknown")
                size_log(label)
            else:
                label = "Unknown"

            # print(size.attrib)
            # The original may not be rotatated
            if label in unwanted_sizes:
                size_log("... nope")
                use = False
            elif foundSize == None:
                size_log("... use default")  
                use = True
            elif (w > foundW and w <= SW) or (h > foundH and h <= SH):
                # Note:  foundW < SW or foundH < SH also 
                size_log("... use bigger but not bigger than screen")  
                use = True
            elif (w < foundW and w >  SW) or (h < foundH and h >= SH):
                # Note:  foundW > SW or foundH > SH also 
                size_log("... use smaller but bigger than screen")  
                use = True
            elif (w > SW and foundW < SW) or (h > SH and foundH < SH):
                # Note:  w < foundW or h < foundH also 
                size_log("... use as current size smaller than screen")  
                use = True

            if use:
                size_log(f"... {foundW} {foundH} to {w} {h}")
                foundSize = size
                foundLabel = label
                foundW = w
                foundH = h

    if foundSize != None:
        url = foundSize.attrib['source']
        scalew = SW / foundW 
        scaleh = SH / foundH 
        scale = min (scaleh, scalew)
        if foundW > foundH:
            counter_add_to_counter(counters, CounterType.SHAPE, "landscape", 1)
        elif foundW < foundH:
            counter_add_to_counter(counters, CounterType.SHAPE, "portrait", 1)
        else:
            counter_add_to_counter(counters, CounterType.SHAPE, "square", 1)

    temp_file = folder + "/tmp.jpg"

    pace_now(True)
    print (f" ---> Downloading {fmt_file(url)} {fmt_title(title)}")
    u = urllib.request.urlretrieve(url, temp_file)
    pace_set()

    # Scale the image to be the perfect size
    if scale != 1:
        img = Image.open(temp_file)
        img = ImageOps.exif_transpose(img)
        actualW, actualH = img.size
        w =  int(float(actualW) * scale)
        h =  int(float(actualH) * scale)
        print(fmt_info(f"      Scaling \'{foundLabel}\' {foundW}x{foundH} by {scale} -> {w}x{h}"))
        img = img.resize((w,h), Image.Resampling.LANCZOS)
        isForceCenter = int(default_attrib(local_env, 'FORCE_CENTER', 0))
        if isForceCenter:
            img = resize_canvas(img, SW, SH)
        img.save(temp_file, 'jpeg', quality=95)
        scaled = 1

    # Get Info for date
    dateTaken = photo.attrib['datetaken']
    if len(dateTaken) > 3:
        year = dateTaken[0:4]
        month = dateTaken[5:7]

        if  title.find(year) == -1:
            if 'approxdate' in tags:
                year = "c" + year + " "
            elif year_tags != None:
                year = year + "." + month.lstrip("0")
                for tag, text in year_tags.items():
                    if tag in tags:
                        if title.find(tag) == -1:
                            year = text + " " 
            else:
                year = year + "." + month.lstrip("0")
        else:
            year = ""

    if ownerName != "":
        ownerName = "[" + ownerName + "]"

    isPublic = int(default_attrib(photo.attrib, 'ispublic', 0))
    if isPublic == 0:
        ownerName += "~"

    countFaves = int(default_attrib(photo.attrib, 'count_faves', 0))
    if countFaves > 0:
        ownerName += "*" + str(countFaves)

    ownerName += " "

    M = local_env['MARGIN']
    WBM = local_env['W_BOX_MARGIN']
    TBM = local_env['T_BOX_MARGIN']
    BBM = local_env['B_BOX_MARGIN']
    Y_OFFSET = default_attrib(local_env, 'Y_OFFSET', 46)

    # Write the title from the image
    img = Image.open(temp_file)
    img = ImageOps.exif_transpose(img)
    canvas = ImageDraw.Draw(img)
    font = ImageFont.truetype(local_env['FONT'], local_env['FONT_SIZE']) 
    actualW, actualH = img.size 
    text = truncate_text(year + ownerName + title, font, actualW - M * 2) 
    print(f"      Text: {fmt_title(text)}")
    y_pos = actualH - Y_OFFSET
    bbox = canvas.textbbox((M, y_pos), text, font = font)
    bbox = (bbox[0] - WBM, 
            bbox[1] - TBM, 
            bbox[2] + WBM * 2, 
            bbox[3] + BBM + TBM)
    canvas.rounded_rectangle(bbox, fill = box_col, 
            outline="gray", width = 1, radius = 8)
    canvas.text((M, y_pos), text, fill = text_col, font = font)
    img.save(temp_file, 'jpeg', quality=95)

    last_update = float(photo.attrib['lastupdate'])
    update_time_on_file(temp_file, last_update)

    # print("renaming %s %s" % (temp_file, path))
    os.rename(temp_file, path)

    return scaled

def authenticate(flickr):
    # May have to authenticate with Flickr.  One time.
    if not flickr.token_valid(perms='read'):

        # Get a request token
        flickr.get_request_token(oauth_callback='oob')

        # Open a browser at the authentication URL. Do this however
        # you want, as long as the user visits that URL.
        authorize_url = flickr.auth_url(perms='read')
        print("Log into flickr then load up this URL:")
        print(authorize_url)

        # Get the verifier code from the user. Do this however you
        # want, as long as the user gives the application the code.
        verifier = str(input('Verifier code: '))

        # Trade the request token for an access token
        flickr.get_access_token(verifier)

def get_walker_type(name):
    walker_type = WalkerType.SET

    if name == 'gallery': 
        walker_type = WalkerType.GALLERY
    elif name == 'tag':
        walker_type = WalkerType.TAG
    elif name == 'faves':
        walker_type = WalkerType.FAVES

    return walker_type 

def show_urls(flickr, file_names):
    for item in file_names: 
        split = item.split('_')
        pace_now(False)
        info  = flickr.photos.getInfo(photo_id = split[0], secret = split[1])
        photo = next(iter(info.findall('photo')))
        urls  = next(iter(photo.findall('urls')))
        url   = next(iter(urls.findall('url')))
        print(fmt_important("      " + url.text))

def show_error(photo, error, newl):
    print(fmt_important("\n      Issue found: "+error+" " + photo.attrib['title']))
    newl = ""

def validate_photo(validation_failed, photo, required_tags, newl):
    attrib = photo.attrib
    fileName = attrib['filename']
    try:
        ownerName = attrib['ownername']
        if ownerName != "":
            return
    except: 
        tags = attrib['tags']
        if attrib['ispublic'] == 0 and ("public" in tags):
            validation_failed.add(fileName)
            show_error(photo, "not public", newl)
        if attrib['title'] == "":
            validation_failed.add(fileName)
            show_error(photo, "no title", newl)
        if "jpg" in attrib['title']:
            validation_failed.add(fileName)
            show_error(photo, "jpg", newl)
        if ".tif" in attrib['title']:
            validation_failed.add(fileName)
            show_error(photo, "tif", newl)
        if "IMG" in attrib['title']:
            validation_failed.add(fileName)
            show_error(photo, "IMG", newl)
        if "DSC" in attrib['title']:
            validation_failed.add(fileName)
            show_error(photo, "DSC", newl)
        if "Dsc" in attrib['title']:
            validation_failed.add(fileName)
            show_error(photo, "Dsc", newl)
        if "_" in attrib['title']:
            validation_failed.add(fileName)
            show_error(photo, "_", newl)

        for tag in required_tags:
            if not tag in tags:
                validation_failed.add(fileName)

def flickr_down_sync(flickr, env, tag_actions, subfolder, in_season, key, walker_type, text_col, box_col, required_tags):
    global local_env
    local_env = env
    count = 0
    deleted = 0
    downloaded = 0
    updated = 0
    scaled = 0
    corrupted = 0
    update = False

    folder = local_env['PATH'] + '/' + subfolder 
    folder = os.path.expanduser(folder)
    start_time = time.time()
    validation_failed = set()

    if not os.path.exists(folder):
        os.makedirs(folder)

    # Enumerate set and download
    
    newl = ""
    tag_count = dict()
    
    if in_season:
        print (f" ---> Requesting photos for {fmt_file(folder)} {fmt_title(key)} {fmt_ok(walker_type)}")
        pace_now(True)
        walker = get_walker(walker_type, flickr, key)

        for photo in walker:
            count += 1
            url, filename = make_url(photo.attrib)
            path = folder + f'/{filename}'
            validate_photo(validation_failed, photo, required_tags, newl)

            if (count % 100) == 0:
                print(fmt_ok(f"\r..... {count} done"), end='')
                newl = "\n"

            tags = photo.attrib["tags"]
            tag_list = tags.split(" ")


            for tag in tag_list:
                counter_add_to_counter(tag_count, CounterType.TAG, tag, 1)

            ownerName = owner_name(photo, tag_actions["by"], tag_list)
            counter_add_to_counter(tag_count, CounterType.OWNER, ownerName, 1)


            isPublic = int(default_attrib(photo.attrib, 'ispublic', 0))
            if isPublic == 0:
                counter_add_to_counter(tag_count, CounterType.PRIVACY, "private", 1)
            else:
                counter_add_to_counter(tag_count, CounterType.PRIVACY, "public", 1)

            try:
                if int(default_attrib(local_env, "force_private", 0))== 1 and int(default_attrib(photo.attrib, 'ispublic', 0)) == 0:
                   raise Exception("private")

                if int(default_attrib(local_env, "force_faves", 0))== 1 and int(default_attrib(photo.attrib, 'count_faves', 0)) > 0:
                   raise Exception("has faves")

                if not exists(path):
                    raise Exception("new")

                if updated_since_download(path, photo):
                    updated += 1
                    raise Exception("updated")
                else:
                    try:
                        im = Image.open(path)
                        im.verify()
                        im.close()
                    except Exception:
                        im.close()
                        corrupted += 1
                        print(fmt_important(f"{newl} ---> {path} corrupted"))
                        raise Exception("corrupted")
            except Exception as e:
                print(f"{newl} ---> #{fmt_info(count)} {fmt_file(path)} {fmt_ok(str(e))}")
                print(newl, end="")
                newl = ""
                scaled += download_photo_scale(flickr, tag_count, tag_actions, ownerName, path, folder, photo,
                        text_col, box_col)
                update = True
                downloaded += 1
    else:
        print (f" ---> Not requesting photos for {fmt_file(folder)} {fmt_title(key)} {fmt_ok(walker_type)}")

    print(fmt_info(f"{newl}***** total count {str(count)}"))

    if (len(validation_failed) > 0):
        print(fmt_important("!!!!! Some photos need checking:")) 
        show_urls(flickr, validation_failed)
        update = True

    if count == 0 and in_season:
        print(fmt_important("***** WARNING - a set of size zero is not supposed to happen"))

    #check to see if it needs to remove photos from folder
    filelist = os.listdir(folder)
    
    if not in_season:
        for f in filelist:
            print(fmt_warn(f" ---> Deleting seasonal {f}"))
            os.remove(folder + f"//{f}")
            deleted += 1
            update = True
    elif count < len(filelist) and count != 0:
        print (" ---> Removing photos")
        # this will get a cached walker
        walker = get_walker(walker_type, flickr, key)
        pics_in_set = set()
        for pic in walker:
            url, filename = make_url(pic.attrib)
            pics_in_set.add(filename)

        for f in filelist:
            if not (f in pics_in_set):
                print(fmt_warn(f" ---> Deleting {f}"))
                os.remove(folder + f"//{f}")
                deleted += 1
                update = True    
        print (" ---> Finished removing")

    data = {"folder"        : subfolder, 
            "count"         : count, 
            "deleted"       : deleted, 
            "updated"       : updated, 
            "downloaded"    : downloaded, 
            "corrupted"     : corrupted, 
            "scaled"        : scaled,
            "needs checking": len(validation_failed) }  

    data = counter_add_up(tag_count, data)

    return update, data

