#!/usr/bin/env python3
# Used just to get fonts
import matplotlib
from matplotlib import font_manager


def main():
    # To get the fonts on the system we use this command
    system_fonts = matplotlib.font_manager.findSystemFonts(fontpaths=None, fontext='ttf')

    for font in system_fonts:
        print(font)

if __name__ == '__main__':
    main()
