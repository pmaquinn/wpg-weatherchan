# wpg-weatherchan
This creates the old-school looking weather channel that was common on Winnipeg cable TV into the 1990s.

![Example of the result, captured from the analog video output](https://github.com/probnot/wpg-weatherchan/blob/master/example1.jpg?raw=true)
![Example of the result, captured from the analog video output](https://github.com/probnot/wpg-weatherchan/blob/master/example2.jpg?raw=true)

## 

This uses 'ECData' from env_canada to get the weather data from Environment Canada. It can be found here: (https://github.com/michaeldavie/env_canada). 

Written for Python 3.11+ - Environment Canada's API has undergone changes since this project was last updated, and as a result the project's previous dependency env_canada 0.6.0 has since depreciated and now requires Python 3.11+ for use with the latest version env_canada 0.20.8. If you're using a Raspberry Pi, Debian 12 (bookworm) or greater is required. I recommend using a [dietpi](https://dietpi.com/#download) image as it contains far less bloat than it's mainline Raspbian counterpart. 


## Installation

Clone the repository 

`git clone pmaquinn/wpg-weatherchan`

Create a Virtual Environment

`python3.11 -m venv path/to/venv`

Activate the Virtual Environment

`source path/to/venv/bin/activate`

Install the dependencies 

`python3.11 -m pip install -r requirements.txt`

Run the program

`python3.11 wpg-weatherchan.py`

???

Profit


**This fork uses the WeatherStar3000 Font from (TWCClassics)[https://twcclassics.com/downloads.html].** This Font is a better match to Winnipeg's old WeatherStar II system that was used back in the day. 

It also uses the fonts VCR OSD Mono (https://www.dafont.com/vcr-osd-mono.font) and 7-Segment Normal (https://blogfonts.com/7-segment-normal.font).

If Star3000 is unavailable, the text falls back to VCR OSD Mono, and should that be Unavailable, it falls back to tkinter's built in font.

Yesterday's high, low, and precipitation come from Environment Canada's daily
historical observations for Winnipeg airport. The date is based on Winnipeg
local time. Values display as `--` until the observations are available.

Tested on Raspberry Pi Zero and Raspberry Pi 3B+. This fork optimizes the code to use smaller chunks when updating, as previously it was timing out on the slower Pi Zero. 3B+ is recommended, however, a requirement. 

The Composite video output in the Raspberry Pi runs at 720x480, so I recommend setting the display to this and not 640x480 (which added a black bar on the side for me).

I've also defaulted the folder for the music directory to the /music folder within the repo, for ease of use. Just put your mp3 files in and they should play automatically.

If you're launching this from an SSH session, I recommend doing so through a script file with the following:
>export DISPLAY=:0.0
>
>python3.11 wpg-weatherchan.py

To launch automatically, create a file in /etc/xdg/autostart/ called "display.desktop" with the following contents (replace my filepath with whatever your location is):
>[Desktop Entry]
>
>Name=WeatherPi
>
>Exec=/usr/bin/python3.11 /home/probnot/WeatherPi/wpg-weatherchan.py

## License

This code is available under the terms of the [MIT License]
