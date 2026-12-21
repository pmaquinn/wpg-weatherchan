# Retro Winnipeg Weather Channel
# By probnot

from tkinter import Tk, Label, Canvas, Frame, TclError
from tkinter import font as tkfont
import time
import datetime
import asyncio
import sys
import textwrap
from zoneinfo import ZoneInfo

if sys.version_info < (3, 11):
    raise SystemExit("Python 3.11+ is required by the current env_canada release (running "
                     + sys.version.split()[0] + "). Use the project's environment: "
                     ".venv\\Scripts\\python.exe wpg-weatherchan.py")

from env_canada import ECHistorical, ECWeather
import feedparser
import pygame
import random
import os
import re
import html

prog = "wpg-weather"
ver = "2.0.9"
DISPLAY_FONTS = ("Star3", "VCR OSD Mono")  # first installed one wins
CLOCK_FONT = "7-Segment Normal"
WINNIPEG_TIMEZONE = ZoneInfo("America/Winnipeg")
WINNIPEG_CLIMATE_STATION = "5023227"
WEATHER_RETRY_SECONDS = 120
WEATHER_RETRY_LIMIT = 8
HOURLY_UPDATE_DELAY_MS = 2000
MARQUEE_STEP = 1.75  # pixels per 10 ms tick (was 1)
yesterday_observation_date = None
yesterday_observations = {}
# 2.0.9 [2024-02-11]
# - Fixed bug that has old blue colour upon launch (line 817), also changed blue to 0x00006D as noted in 2.0.8 but missed
# - Updated RSS section -- old code assumed at least 8 entries. new code is flexible up to max pixel size, also fixed it so it actually refreshes
# - Changed RSS scroll time to 2ms (was 5ms) to match original videon/shaw feed
# 2.0.8 [2024-01-20]
#   BUGFIX:
# - Added try functions to weather update (line 610 & 619) to prevent crashing once running - program will still crash if weather update fails on initial launch
# - Updated RSS feed URL to use CTV News (Thanks Tekhnocyte!)
# - Added code in screen 4 to avoid colour not changing if page is skipped
# - moved print/debug messages to new function debug_msg. Can enable/disable, select verbosity, add datestamp
#   IMPROVEMENT/MISC:
# - Updated channel listings on page 11 / removed pages 12 and 13
# - Increased vertical size of center page / moved text locations
# - Changed red colour from 0xBC0000 to 0x6D0000, changed blue colour from 0x0000A5 to 0x00006D (better visibility on b&w TVs)
# - Increased time between page changes to 20sec (was 10sec)
# 2.0.7 [2023-09-11]
# - Updated CityofWinnipeg RSS feed URL (old URL 404)
# 2.0.6 [2023-09-02]
# - Updated channel listings
# 2.0.5 - Skipped
# 2.0.4 [2023-06-06]
# - Line 89 humidex typo
# - Line 203 fixed high/low yesterday temp - added check for nonetype   
# 2.0.3
# - Updated channel listings
# 2.0.1
# - Changed forecast time to use current time when updating weather - the date and time from forecast_time in env_canada returns odd results
# - Changed UV INDEX to show -- instead of blank if no index is present

# DEF clock Updater
def clock():

    current = time.strftime("%H%M%S")
    for label, digits in zip(clock_digits, (current[:2], current[2:4], current[4:])):
        label.configure(text=digits)
    root.after(1000, clock) # run every 1sec
    
# DEF main weather pages 
def weather_page(PageColour, PageNum):

    # pull in current seconds and minutes -- to be used to cycle the middle section every 30sec
    
    time_sec = time.localtime().tm_sec
    time_min = time.localtime().tm_min
    
    days = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
    months = [" ", "JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]    
    linebreak = ['\n']

    PageTotal = 11

    if (PageNum == 1):
        
        # ===================== Screen 1 =====================
        # Today's day/date + specific weather conditions
        debug_msg(("WEATHER_PAGE-display page " + str(PageNum)),2)             
        
        # get local timezone to show on screen
        local_tz = datetime.datetime.now(datetime.timezone.utc).astimezone().tzinfo
        
        # weather data
        temp_cur = str(ec_en_wpg.conditions["temperature"]["value"])
        temp_high = str(ec_en_wpg.conditions["high_temp"]["value"])
        temp_low = str(ec_en_wpg.conditions["low_temp"]["value"])
        humidity = str(ec_en_wpg.conditions["humidity"]["value"])
        condition = ec_en_wpg.conditions["condition"]["value"]
        pressure = str(ec_en_wpg.conditions["pressure"]["value"])   
        tendency = ec_en_wpg.conditions["tendency"]["value"]
        dewpoint = str(ec_en_wpg.conditions["dewpoint"]["value"])
        uv_value = weather_value(ec_en_wpg, "uv_index")
        uv_index = str(uv_value) if uv_value != "" else "--"
        pop = str(weather_value(ec_en_wpg, "pop", 0))
        
        # check severity of uv index
        if uv_value != "":
            if uv_value <= 2:
                uv_cat = "LOW"
            elif uv_value <= 5:
                uv_cat = "MODERT"
            elif uv_value <= 7:
                uv_cat = "HIGH"
            elif uv_value <= 10:
                uv_cat = "V.HIGH"
            else:
                uv_cat = "EXTRM"
        else:
            uv_cat = ""
        
        # check if windchill or humidex is present, if neither leave area blank
        if ("value" in ec_en_wpg.conditions["wind_chill"] and ec_en_wpg.conditions["wind_chill"]["value"] != None):
            windchill = str(ec_en_wpg.conditions["wind_chill"]["value"])
            windchildex = "WIND CHILL " + windchill + " C"
        elif ("value" in ec_en_wpg.conditions["humidex"] and ec_en_wpg.conditions["humidex"]["value"] != None):
            humidex = str(ec_en_wpg.conditions["humidex"]["value"])
            windchildex = "HUMIDEX " + humidex + " C       "
        else:
            windchildex = ""
        
        # check if there is wind - if not, display NO WIND
        if ("value" in ec_en_wpg.conditions["wind_dir"] and ec_en_wpg.conditions["wind_dir"]["value"] != None):        
            wind_dir = ec_en_wpg.conditions["wind_dir"]["value"]
            wind_spd = str(ec_en_wpg.conditions["wind_speed"]["value"])
            windstr = "WIND " + wind_dir + " " + wind_spd + " KMH"
        else:
            windstr = "NO WIND"
                
        # check visibility, if no data then show --
        if ("value" in ec_en_wpg.conditions["visibility"] and ec_en_wpg.conditions["visibility"]["value"] != None):
            visibility = str(ec_en_wpg.conditions["visibility"]["value"])
            visibstr = "VISBY " + visibility.rjust(5," ") + " KM         "
        else:
            visibstr = "VISBY    -- KM         "
     
        # create 8 lines of text     
        s1 = ("WINNIPEG " + real_forecast_time + " " + str(local_tz) + "  " + real_forecast_date.upper()).center(35," ")
        s2 = "TEMP  " + temp_cur.rjust(5," ") + " C                "
        s2 = s2[0:24] + " HIGH " + temp_high.rjust(3," ") + " C"
        s3 = word_short(condition,24) + "                         "
        s3 = s3[0:24] + "  LOW " + temp_low.rjust(3," ") + " C"
        s4 = ("CHANCE OF PRECIP. " + pop + " %").center(35," ")
        s5 = "HUMID  " + humidity.rjust(5," ") + " %         "
        s5 = s5[0:18] + windstr.rjust(17," ")
        s6 = visibstr[0:18] + windchildex.rjust(17," ")
        s7 = "DEW   " + dewpoint.rjust(5," ") + " C         " 
        s7 = s7[0:18] + ("UV INDEX " + uv_index + " " + uv_cat).rjust(17," ")
        s8 = ("PRESSURE " + pressure + " KPA AND " + tendency.upper()).center(35," ")

    elif (PageNum == 2):
    
        # ===================== Screen 2 =====================
        # text forecast for 5 days - page 1 of 3
        debug_msg(("WEATHER_PAGE-display page " + str(PageNum)),2)  

        # pull text forecasts from env_canada
        day1 = str(weather_value(ec_en_wpg, "text_summary", "Forecast unavailable")).upper()
        wsum_day1 = textwrap.wrap(day1, 35)
        wsum_days = []
        for forecast in ec_en_wpg.daily_forecasts[:6]:
            period = str(forecast.get("period", "")).upper()
            summary = str(forecast.get("text_summary", "")).upper()
            wsum_days.append(textwrap.wrap(period + (".." if period and summary else "") + summary, 35))
        
        # build text_forecast string
        global text_forecast
        text_forecast = wsum_day1 + linebreak
        for wrapped_day in wsum_days:
            text_forecast = text_forecast + wrapped_day + linebreak
    
        # create 8 lines of text
        s1 = "WINNIPEG CITY FORECAST".center(35," ")
        s2 = (text_forecast[0]).center(35," ") if len(text_forecast) >= 1 else " "
        s3 = (text_forecast[1]).center(35," ") if len(text_forecast) >= 2 else " "
        s4 = (text_forecast[2]).center(35," ") if len(text_forecast) >= 3 else " "
        s5 = (text_forecast[3]).center(35," ") if len(text_forecast) >= 4 else " "
        s6 = (text_forecast[4]).center(35," ") if len(text_forecast) >= 5 else " "
        s7 = (text_forecast[5]).center(35," ") if len(text_forecast) >= 6 else " "
        s8 = (text_forecast[6]).center(35," ") if len(text_forecast) >= 7 else " "

    elif (PageNum == 3):
    
        # ===================== Screen 3 =====================
        # text forecast for 5 days - page 2 of 3
        # Screen 1 must run first as it sets up variables
        debug_msg(("WEATHER_PAGE-display page " + str(PageNum)),2) 
        
        # create 8 lines of text
        s1 = "WINNIPEG CITY FORECAST CONT'D".center(35," ")
        s2 = (text_forecast[7]).center(35," ") if len(text_forecast) >= 8 else " "
        s3 = (text_forecast[8]).center(35," ") if len(text_forecast) >= 9 else " "
        s4 = (text_forecast[9]).center(35," ") if len(text_forecast) >= 10 else " "
        s5 = (text_forecast[10]).center(35," ") if len(text_forecast) >= 11 else " "
        s6 = (text_forecast[11]).center(35," ") if len(text_forecast) >= 12 else " "
        s7 = (text_forecast[12]).center(35," ") if len(text_forecast) >= 13 else " "
        s8 = (text_forecast[13]).center(35," ") if len(text_forecast) >= 14 else " " 

    elif (PageNum == 4):
 
        # ===================== Screen 4 =====================
        # text forecast for 5 days - page 3 of 3 -- optional
        # Screen 1 must run first as it sets up variables   
        
        # check if this page is needed
        if len(text_forecast) <= 14:
            debug_msg(("WEATHER_PAGE-display page " + str(PageNum) + " skipped!"),2)
            PageNum = PageNum + 1 #skip this page
            s1 = s2 = s3 = s4 = s5 = s6 = s7 = s8 = ""
        else:
            debug_msg(("WEATHER_PAGE-display page " + str(PageNum)),2)   
        
            # create 8 lines of text       
            s1 = "WINNIPEG CITY FORECAST CONT'D".center(35," ")
            s2 = (text_forecast[14]).center(35," ") if len(text_forecast) >= 15 else " "       
            s3 = (text_forecast[15]).center(35," ") if len(text_forecast) >= 16 else " "        
            s4 = (text_forecast[16]).center(35," ") if len(text_forecast) >= 17 else " "
            s5 = (text_forecast[17]).center(35," ") if len(text_forecast) >= 18 else " "
            s6 = (text_forecast[18]).center(35," ") if len(text_forecast) >= 19 else " "
            s7 = (text_forecast[19]).center(35," ") if len(text_forecast) >= 20 else " "
            s8 = (text_forecast[20]).center(35," ") if len(text_forecast) >= 21 else " "                  
    
    elif (PageNum == 5):
    
        # ===================== Screen 5 =====================
        # Weather States
        debug_msg(("WEATHER_PAGE-display page " + str(PageNum)),2)        
 
        # weather data 
        temp_cur = str(ec_en_wpg.conditions["temperature"]["value"]) 
        temp_high = str(ec_en_wpg.conditions["high_temp"]["value"])
        temp_low = str(ec_en_wpg.conditions["low_temp"]["value"])
       
        yest_high = yesterday_value("maxtemp")
        yest_low = yesterday_value("mintemp")
        temp_yest_high = str(round(yest_high)) if yest_high is not None else "--"
        temp_yest_low = str(round(yest_low)) if yest_low is not None else "--"
        
        temp_norm_high =str(ec_en_wpg.conditions["normal_high"]["value"])
        temp_norm_low =str(ec_en_wpg.conditions["normal_low"]["value"])      

        # create 8 lines of text   
        s1 = ("TEMPERATURE STATISTICS FOR WINNIPEG").center(35," ")
        s2 = "       CURRENT " + temp_cur.rjust(5," ") + " C  "
        s3 = ""
        s4 = "                 LOW    HIGH"
        s5 = "        TODAY   " + temp_low.rjust(3," ") + " C  " + temp_high.rjust(3," ") + " C"
        s6 = "    YESTERDAY   " + temp_yest_low.rjust(3," ") + " C  " + temp_yest_high.rjust(3," ") + " C"
        s7 = "       NORMAL   " + temp_norm_low.rjust(3," ") + " C  " + temp_norm_high.rjust(3," ") + " C"
        s8 = ""
    
    elif (PageNum == 6):    
    
        # ===================== Screen 6 =====================
        # Manitoba and Regional Temperatures & Conditions
        debug_msg(("WEATHER_PAGE-display page " + str(PageNum)),2)

        day = days[datetime.datetime.today().weekday()]
        month = str(months[(ec_en_wpg.forecast_time.month)])         
        daynum = str(ec_en_wpg.forecast_time.day)
        year = str(ec_en_wpg.forecast_time.year)
 
        temp_brn = str(ec_en_brn.conditions["temperature"]["value"])
        temp_thm = str(ec_en_thm.conditions["temperature"]["value"])
        temp_tps = str(ec_en_tps.conditions["temperature"]["value"])    
        temp_fln = str(ec_en_fln.conditions["temperature"]["value"])  
        temp_chu = str(ec_en_chu.conditions["temperature"]["value"]) 
        temp_ken = str(ec_en_ken.conditions["temperature"]["value"])  
        temp_tby = str(ec_en_tby.conditions["temperature"]["value"])   

        cond_brn = (ec_en_brn.conditions["condition"]["value"]) if ("value" in ec_en_brn.conditions["condition"] and ec_en_brn.conditions["condition"]["value"] != None) else " "
        cond_thm = (ec_en_thm.conditions["condition"]["value"]) if ("value" in ec_en_thm.conditions["condition"] and ec_en_thm.conditions["condition"]["value"] != None) else " "   
        cond_tps = (ec_en_tps.conditions["condition"]["value"]) if ("value" in ec_en_tps.conditions["condition"] and ec_en_tps.conditions["condition"]["value"] != None) else " "
        cond_fln = (ec_en_fln.conditions["condition"]["value"]) if ("value" in ec_en_fln.conditions["condition"] and ec_en_fln.conditions["condition"]["value"] != None) else " "
        cond_chu = (ec_en_chu.conditions["condition"]["value"]) if ("value" in ec_en_chu.conditions["condition"] and ec_en_chu.conditions["condition"]["value"] != None) else " "
        cond_ken = (ec_en_ken.conditions["condition"]["value"]) if ("value" in ec_en_ken.conditions["condition"] and ec_en_ken.conditions["condition"]["value"] != None) else " "
        cond_tby = (ec_en_tby.conditions["condition"]["value"]) if ("value" in ec_en_tby.conditions["condition"] and ec_en_tby.conditions["condition"]["value"] != None) else " "
        
        # create 8 lines of text   
        s1=(real_forecast_date.upper()).center(35," ")
        s2="BRANDON     " + temp_brn.rjust(5," ") + " C    "
        s2= s2[0:20] + word_short(cond_brn,13)[0:13]
        s3="THE PAS     " + temp_tps.rjust(5," ") + " C     "
        s3= s3[0:20] + word_short(cond_tps,13)[0:13]
        s4="FLIN FLON   " + temp_fln.rjust(5," ") + " C     "
        s4= s4[0:20] + word_short(cond_fln,13)[0:13]
        s5="THOMPSON    " + temp_thm.rjust(5," ") + " C     "
        s5= s5[0:20] + word_short(cond_thm,13)[0:13]
        s6="CHURCHILL   " + temp_chu.rjust(5," ") + " C     "
        s6= s6[0:20] + word_short(cond_chu,13)[0:13]
        s7="KENORA      " + temp_ken.rjust(5," ") + " C     "
        s7= s7[0:20] + word_short(cond_ken,13)[0:13]
        s8="THUNDER BAY " + temp_tby.rjust(5," ") + " C     "
        s8= s8[0:20] + word_short(cond_tby,13)[0:13]

    elif (PageNum == 7):
    
        # ===================== Screen 7 =====================
        # Western Canada Temperatures & Conditions       
        debug_msg(("WEATHER_PAGE-display page " + str(PageNum)),2) 
        
        day = days[datetime.datetime.today().weekday()]
        month = str(months[(ec_en_wpg.forecast_time.month)])         
        daynum = str(ec_en_wpg.forecast_time.day)
        year = str(ec_en_wpg.forecast_time.year)
 
        temp_vic = str(ec_en_vic.conditions["temperature"]["value"])
        temp_van = str(ec_en_van.conditions["temperature"]["value"])
        temp_edm = str(ec_en_edm.conditions["temperature"]["value"])    
        temp_cal = str(ec_en_cal.conditions["temperature"]["value"])  
        temp_ssk = str(ec_en_ssk.conditions["temperature"]["value"])  
        temp_reg = str(ec_en_reg.conditions["temperature"]["value"])   
        temp_wht = str(ec_en_wht.conditions["temperature"]["value"]) 

        cond_vic = (ec_en_vic.conditions["condition"]["value"]) if ("value" in ec_en_vic.conditions["condition"] and ec_en_vic.conditions["condition"]["value"] != None) else " "
        cond_van = (ec_en_van.conditions["condition"]["value"])[0:13] if ("value" in ec_en_van.conditions["condition"] and ec_en_van.conditions["condition"]["value"] != None) else " "   
        cond_edm = (ec_en_edm.conditions["condition"]["value"])[0:13] if ("value" in ec_en_edm.conditions["condition"] and ec_en_edm.conditions["condition"]["value"] != None) else " "
        cond_cal = (ec_en_cal.conditions["condition"]["value"])[0:13] if ("value" in ec_en_cal.conditions["condition"] and ec_en_cal.conditions["condition"]["value"] != None) else " "
        cond_ssk = (ec_en_ssk.conditions["condition"]["value"])[0:13] if ("value" in ec_en_ssk.conditions["condition"] and ec_en_ssk.conditions["condition"]["value"] != None) else " "
        cond_reg = (ec_en_reg.conditions["condition"]["value"])[0:13] if ("value" in ec_en_reg.conditions["condition"] and ec_en_reg.conditions["condition"]["value"] != None) else " "
        cond_wht = (ec_en_wht.conditions["condition"]["value"])[0:13] if ("value" in ec_en_wht.conditions["condition"] and ec_en_wht.conditions["condition"]["value"] != None) else " "
        
        # create 8 lines of text    
        s1=(real_forecast_date.upper()).center(35," ")
        s2="VICTORIA    " + temp_vic.rjust(5," ") + " C     "
        s2= s2[0:20] + word_short(cond_vic,13)[0:13]
        s3="VANCOUVER   " + temp_van.rjust(5," ") + " C     "
        s3= s3[0:20] + word_short(cond_van,13)[0:13]
        s4="EDMONTON    " + temp_edm.rjust(5," ") + " C     "
        s4= s4[0:20] + word_short(cond_edm,13)[0:13]
        s5="CALGARY     " + temp_cal.rjust(5," ") + " C     "
        s5= s5[0:20] + word_short(cond_cal,13)[0:13]
        s6="SASKATOON   " + temp_ssk.rjust(5," ") + " C     "
        s6= s6[0:20] + word_short(cond_ssk,13)[0:13]
        s7="REGINA      " + temp_reg.rjust(5," ") + " C     "
        s7= s7[0:20] + word_short(cond_reg,13)[0:13]
        s8="WHITEHORSE  " + temp_wht.rjust(5," ") + " C     "
        s8= s8[0:20] + word_short(cond_wht,13)[0:13]
             
    elif (PageNum == 8):   
    
        # ===================== Screen 8 =====================
        # Eastern Canada Temperatures & Conditions       
        debug_msg(("WEATHER_PAGE-display page " + str(PageNum)),2)
        
        day = days[datetime.datetime.today().weekday()]
        month = str(months[(ec_en_wpg.forecast_time.month)])         
        daynum = str(ec_en_wpg.forecast_time.day)
        year = str(ec_en_wpg.forecast_time.year)
 
        temp_tor = str(ec_en_tor.conditions["temperature"]["value"])
        temp_otw = str(ec_en_otw.conditions["temperature"]["value"])
        temp_qbc = str(ec_en_qbc.conditions["temperature"]["value"])    
        temp_mtl = str(ec_en_mtl.conditions["temperature"]["value"])  
        temp_frd = str(ec_en_frd.conditions["temperature"]["value"])  
        temp_hal = str(ec_en_hal.conditions["temperature"]["value"])   
        temp_stj = str(ec_en_stj.conditions["temperature"]["value"]) 

        cond_tor = (ec_en_tor.conditions["condition"]["value"]) if ("value" in ec_en_tor.conditions["condition"] and ec_en_tor.conditions["condition"]["value"] != None) else " "
        cond_otw = (ec_en_otw.conditions["condition"]["value"]) if ("value" in ec_en_otw.conditions["condition"] and ec_en_otw.conditions["condition"]["value"] != None) else " "   
        cond_qbc = (ec_en_qbc.conditions["condition"]["value"]) if ("value" in ec_en_qbc.conditions["condition"] and ec_en_qbc.conditions["condition"]["value"] != None) else " "
        cond_mtl = (ec_en_mtl.conditions["condition"]["value"]) if ("value" in ec_en_mtl.conditions["condition"] and ec_en_mtl.conditions["condition"]["value"] != None) else " "
        cond_frd = (ec_en_frd.conditions["condition"]["value"]) if ("value" in ec_en_frd.conditions["condition"] and ec_en_frd.conditions["condition"]["value"] != None) else " "
        cond_hal = (ec_en_hal.conditions["condition"]["value"]) if ("value" in ec_en_hal.conditions["condition"] and ec_en_hal.conditions["condition"]["value"] != None) else " "
        cond_stj = (ec_en_stj.conditions["condition"]["value"]) if ("value" in ec_en_stj.conditions["condition"] and ec_en_stj.conditions["condition"]["value"] != None) else " "
        
        # create 8 lines of text    
        s1=(real_forecast_date.upper()).center(35," ")
        s2="TORONTO     " + temp_tor.rjust(5," ") + " C    "
        s2= s2[0:20] + word_short(cond_tor,13)[0:13]
        s3="OTTAWA      " + temp_otw.rjust(5," ") + " C     "
        s3= s3[0:20] + word_short(cond_otw,13)[0:13]
        s4="QUEBEC CITY " + temp_qbc.rjust(5," ") + " C     "
        s4= s4[0:20] + word_short(cond_qbc,13)[0:13]
        s5="MONTREAL    " + temp_mtl.rjust(5," ") + " C     "
        s5= s5[0:20] + word_short(cond_mtl,13)[0:13]
        s6="FREDERICTON " + temp_frd.rjust(5," ") + " C     "
        s6= s6[0:20] + word_short(cond_frd,13)[0:13]
        s7="HALIFAX     " + temp_hal.rjust(5," ") + " C     "
        s7= s7[0:20] + word_short(cond_hal,13)[0:13]
        s8="ST.JOHN'S   " + temp_stj.rjust(5," ") + " C     "
        s8= s8[0:20] + word_short(cond_stj,13)[0:13]
    
    elif (PageNum == 9):
        
        # ===================== Screen 9 =====================
        # hourly forecast
        debug_msg(("WEATHER_PAGE-display page " + str(PageNum)),2)
 
        # convert hourly forecast data in 2 hour intervals to lists
        hourly = ec_en_wpg.hourly_forecasts
        selected = [hourly[index] for index in range(0, min(len(hourly), 13), 2)]
        hrly_period = [item.get("period") for item in selected]
        hrly_temp = [item.get("temperature") for item in selected]
        hrly_cond = [str(item.get("condition") or "") for item in selected]
        
        # convert period to local time
        hrly_period_local = [x.astimezone() if hasattr(x, "astimezone") else None for x in hrly_period]

        # create 8 lines of text           
        s1 = ("WINNIPEG HOURLY FORECAST").center(35," ")
        hourly_lines = []
        for index in range(7):
            if index < len(hrly_period_local) and hrly_period_local[index] is not None:
                period = hrly_period_local[index]
                period_text = local_clock_hour(period)
                temperature = hrly_temp[index] if hrly_temp[index] is not None else "--"
                condition = word_short(hrly_cond[index], 12)[:13]
                line = (period_text.rjust(8) +
                        str(temperature).rjust(3) + " C " + condition.ljust(13)).center(35)
            else:
                line = ""
            hourly_lines.append(line)
        s2, s3, s4, s5, s6, s7, s8 = hourly_lines
    
    elif (PageNum == 10):

        # ===================== Screen 10 =====================
        # preciptation page
        debug_msg(("WEATHER_PAGE-display page " + str(PageNum)),2)        
    
        def precip_text(weather):
            value = weather_value(weather, "pop")
            return str(value) + " %" if value != "" else "NIL"

        wpg_precip = precip_text(ec_en_wpg)
        brn_precip = precip_text(ec_en_brn)
        tps_precip = precip_text(ec_en_tps)
        fln_precip = precip_text(ec_en_fln)
        thm_precip = precip_text(ec_en_thm)
        chu_precip = precip_text(ec_en_chu)
        yest_value = yesterday_value("totalprecipitation")
        yest_precip = str(yest_value) + " MM" if yest_value is not None else "-- MM"
    
        # create 8 lines of text   
        s1 = ("MANITOBA PRECIPITATION FORECAST").center(35," ")
        s2 = "    TODAY WINNIPEG  " + (wpg_precip).rjust(5," ")
        s3 = "          BRANDON   " + (brn_precip).rjust(5," ")
        s4 = "          THE PAS   " + (tps_precip).rjust(5," ")
        s5 = "          FLIN FLON " + (fln_precip).rjust(5," ")
        s6 = "          THOMPSON  " + (thm_precip).rjust(5," ")
        s7 = "          CHURCHILL " + (chu_precip).rjust(5," ")
        s8 = " PREV DAY WINNIPEG  " + (yest_precip).rjust(7," ")

    elif (PageNum == 11):    
        
        # ===================== Screen 11 =====================
        # custom/extra page - currently used for my channel listing
        # to disable this page, set PageTotal to 10
        debug_msg(("WEATHER_PAGE-display page " + str(PageNum)),2)         
      
        s1 = "==========CHANNEL LISTING=========="
        channel_rows = (
            (("2", "SIMPSNS"), ("13.1", "CITY"), ("50", "SECUR")),
            (("3.1", "CBC FR."), ("14", "90sTV"), ("54", "COMEDY")),
            (("6", "60s/70s"), ("16", "TOONS"), ("61", "MUSIC")),
            (("6.1", "CBC"), ("22", "GLOBAL"), ("64", "WEATHR")),
            (("7.1", "CTV"), ("24", "80sTV")),
            (("9.1", "GLOBAL"), ("35.1", "FAITH")),
            (("10", "CBC"), ("45", "CHROMECAST")),
        )
        channel_lines = [
            "".join(f"{number:>4} {name:<10}" for number, name in row).ljust(45)
            for row in channel_rows
        ]
        s2, s3, s4, s5, s6, s7, s8 = channel_lines

    # create the canvas for middle page text

    weather = next(
        (widget for widget in root.winfo_children()
         if isinstance(widget, Canvas) and getattr(widget, "_weather_canvas", False)),
        None,
    )
    if weather is None:
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        middle_height = screen_height - 2 * BAND_HEIGHT
        weather = Canvas(root, height=middle_height, width=screen_width, bg=PageColour,
                         highlightthickness=0)
        weather._weather_canvas = True
        weather.place(x=0, y=BAND_HEIGHT)
        line_height = middle_height / 8
        weather_font = fit_font(DISPLAY_FONT_FAMILY, "M" * 35,
                                screen_width * 0.84, line_height * 0.9)
        weather_heading_font = fit_font(DISPLAY_FONT_FAMILY, "M" * 35,
                                        screen_width * 0.84, line_height * 0.9,
                                        weight="bold")
        weather._weather_text_items = []
        for index in range(8):
            font = weather_heading_font if index == 0 else weather_font
            text_x = (screen_width - font.measure("M" * 35)) / 2
            item = weather.create_text(text_x, (index + 0.5) * line_height,
                                       anchor="w", text="", font=font, fill="white")
            weather._weather_text_items.append(item)
        weather._weather_fonts = (weather_font, weather_heading_font)
        weather._overflow_fonts = []
    else:
        weather.configure(bg=PageColour, highlightbackground=PageColour)

    overflow_fonts = []
    for index, (item, text) in enumerate(zip(weather._weather_text_items, (s1, s2, s3, s4, s5, s6, s7, s8))):
        text = text.replace("\n", "").ljust(35)
        font = weather._weather_fonts[1 if index == 0 else 0]
        if font.measure(text) > SCREEN_WIDTH * 0.84:
            font = fit_font(DISPLAY_FONT_FAMILY, text, SCREEN_WIDTH * 0.84,
                            font.metrics("linespace"), weight=font.cget("weight"))
            overflow_fonts.append(font)
        _, y = weather.coords(item)
        weather.coords(item, (SCREEN_WIDTH - font.measure(text)) / 2, y)
        weather.itemconfigure(item, text=text, font=font)
    weather._overflow_fonts = overflow_fonts
    
    # Toggle Page Colour between Red & Blue
    if (PageColour == "#00006D"): # blue
        PageColour = "#6D0000" # red
    else:
        PageColour = "#00006D" # blue
        
    # Increment Page Number or Reset
    if (PageNum < PageTotal):
        PageNum = PageNum + 1
    elif (PageNum >= PageTotal):
        PageNum = 1
    
    root.after(20000, weather_page, PageColour, PageNum) # re-run every 20sec from program launch

# DEF update weather for all cities
def weather_update(group):
    global real_forecast_time, real_forecast_date
    global yesterday_observation_date, yesterday_observations

    groups = {
        1: [ec_en_wpg, ec_en_brn, ec_en_thm, ec_en_tps, ec_en_fln, ec_en_chu, ec_en_ken, ec_en_tby],
        2: [ec_en_vic, ec_en_van, ec_en_edm, ec_en_cal, ec_en_ssk, ec_en_reg, ec_en_wht],
        3: [ec_en_tor, ec_en_otw, ec_en_qbc, ec_en_mtl, ec_en_frd, ec_en_hal, ec_en_stj],
    }

    t1 = datetime.datetime.now().timestamp()
    timechk = t1 - updt_tstp[group]
    if timechk <= 1800 and group != 0:
        debug_msg(("WEATHER_UPDATE-weather group " + str(group) + " not updated. only ~" + str(round(timechk//60)) + " minutes elapsed out of required 30"), 1)
        return

    selected_groups = range(1, 4) if group == 0 else [group]
    stations = [station for selected in selected_groups for station in groups[selected]]
    historical_date = winnipeg_yesterday() if 1 in selected_groups else None
    history = None
    if historical_date is not None:
        try:
            history = ECHistorical(
                station_id=WINNIPEG_CLIMATE_STATION,
                year=historical_date.year,
                month=historical_date.month,
                day=historical_date.day,
                timeframe=2,
            )
        except Exception as exc:
            # older env_canada releases use a different ECHistorical API
            yesterday_observation_date = historical_date
            yesterday_observations = {}
            debug_msg("WEATHER_UPDATE-yesterday's observations unavailable: " + repr(exc), 1)

    async def update_stations():
        limit = asyncio.Semaphore(3)

        async def limited(coro):
            async with limit:
                return await coro

        updates = [limited(station.update()) for station in stations]
        if history is not None:
            updates.append(limited(history.update()))
        return await asyncio.gather(*updates, return_exceptions=True)

    try:
        results = asyncio.run(update_stations())
    except RuntimeError as exc:
        debug_msg(("WEATHER_UPDATE-update failed: " + str(exc)), 1)
        return

    for result in results[:len(stations)]:
        if isinstance(result, Exception):
            debug_msg(("WEATHER_UPDATE-station update failed: " + repr(result)), 1)

    if history is not None:
        yesterday_observation_date = historical_date
        if isinstance(results[-1], Exception):
            yesterday_observations = {}
            debug_msg("WEATHER_UPDATE-yesterday's observations failed: " + repr(results[-1]), 1)
        else:
            yesterday_observations = history.station_data.get(str(historical_date), {})
            if not yesterday_observations:
                debug_msg("WEATHER_UPDATE-no observations available for " + str(historical_date), 1)

    for selected in selected_groups:
        updt_tstp[selected] = datetime.datetime.now().timestamp()

    now = datetime.datetime.now()
    real_forecast_time = now.strftime("%I %p").lstrip("0")
    if real_forecast_time == "12 PM":
        real_forecast_time = "NOON"
    real_forecast_date = now.strftime("%a %b %d/%Y")
    t = datetime.datetime.now().timestamp() - t1
    debug_msg(("WEATHER_UPDATE-weather group " + str(group) + " updated in " + str(round(t,2)) + " seconds"), 1)

# DEF milliseconds until just after the next top of the hour
def ms_until_next_hour(now):
    next_hour = now.replace(minute=0, second=0, microsecond=0) + datetime.timedelta(hours=1)
    return round((next_hour - now).total_seconds() * 1000) + HOURLY_UPDATE_DELAY_MS

# DEF check that Winnipeg's observation is from the current hour
def weather_is_current(now):
    observed = weather_value(ec_en_wpg, "observationTime")
    if not hasattr(observed, "astimezone"):
        return False
    # rounding to the nearest hour tolerates an update that starts a moment early
    expected_hour = (now + datetime.timedelta(minutes=30)).replace(minute=0, second=0, microsecond=0)
    return observed.astimezone() >= expected_hour.astimezone()

# DEF update all weather on the hour; Environment Canada posts each hour's
# observation a few minutes late, so retry until the new observation arrives
def scheduled_weather_update(retries_left=WEATHER_RETRY_LIMIT):
    now = datetime.datetime.now()
    debug_msg("SCHEDULED_WEATHER_UPDATE-launching weather update", 1)
    try:
        weather_update(0)
    except Exception as exc:
        debug_msg("SCHEDULED_WEATHER_UPDATE-ENV_CANADA_ERROR: " + repr(exc), 1)
    if retries_left > 0 and not weather_is_current(now):
        debug_msg("SCHEDULED_WEATHER_UPDATE-current observation not available yet, retrying in "
                  + str(WEATHER_RETRY_SECONDS) + " seconds", 1)
        root.after(WEATHER_RETRY_SECONDS * 1000, scheduled_weather_update, retries_left - 1)
        return
    root.after(ms_until_next_hour(datetime.datetime.now()), scheduled_weather_update)

# DEF strip HTML tags/entities from RSS text
def plain_text(text):
    text = html.unescape(re.sub(r"<[^>]+>", " ", str(text)))
    return re.sub(r"\s+", " ", text).strip()

# DEF split marquee text into short pieces; one huge canvas text item stops
# rendering once it is scrolled past about 32,000 pixels on Windows
def marquee_chunks(message, measure, max_chars=250):
    chunks = []
    offset = 0
    for start in range(0, len(message), max_chars):
        text = message[start:start + max_chars]
        width = measure(text)
        chunks.append((text, offset, width))
        offset += width
    return chunks

# DEF bottom marquee scrolling text
def bottom_marquee():
    url = "https://www.cbc.ca/webfeed/rss/rss-canada-manitoba"
    pad = " " * 35
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    scale = min(screen_width / 720, screen_height / 480)
    marquee_height = BAND_HEIGHT
    marquee_y = screen_height - marquee_height
    marquee_width = screen_width
    marquee = Canvas(root, height=marquee_height, width=marquee_width, bg="green",
                     highlightthickness=0)
    marquee.place(x=0, y=marquee_y)
    marquee_font_size = max(12, round(25 * scale))
    marquee_font = tkfont.Font(root=root, family=DISPLAY_FONT_FAMILY, size=marquee_font_size)
    marquee_inset = round(80 * screen_width / 720)

    state = {"message": pad, "pixels": 730, "position": 1, "chunks": []}

    def place_chunks():
        # only chunks inside the visible band are positioned, keeping coordinates small
        for chunk in state["chunks"]:
            x = round(marquee_inset + chunk["offset"] - state["position"])
            visible = x + chunk["width"] > 0 and x < marquee_width
            if visible:
                marquee.coords(chunk["id"], x, marquee_height // 2)
            if visible != chunk["visible"]:
                marquee.itemconfigure(chunk["id"], state="normal" if visible else "hidden")
                chunk["visible"] = visible

    def refresh_feed():
        nonlocal state
        try:
            feed = feedparser.parse(url, agent="Mozilla/5.0 WpgWeatherChan/" + ver)
            descriptions = []
            for entry in getattr(feed, "entries", [])[:20]:
                description = plain_text(entry.get("description", ""))
                if description:
                    descriptions.append(description)
            mrq_msg = pad + (pad.join(descriptions) if descriptions else "WINNIPEG NEWS UNAVAILABLE")
            mrq_msg = mrq_msg.upper()
            state["message"] = pad + mrq_msg + pad
            chunks = marquee_chunks(state["message"], marquee_font.measure)
            marquee.delete("all")
            state["chunks"] = [
                {"id": marquee.create_text(0, marquee_height // 2, anchor="w", text=text,
                                           font=marquee_font, fill="white", state="hidden"),
                 "offset": offset, "width": width, "visible": False}
                for text, offset, width in chunks
            ]
            state["pixels"] = max(730, chunks[-1][1] + chunks[-1][2])
            state["position"] = 1
            place_chunks()
            debug_msg("BOTTOM_MARQUEE-RSS feed refreshed", 1)
        except Exception as exc:
            debug_msg("BOTTOM_MARQUEE-RSS feed error: " + str(exc), 1)

    def scroll():
        try:
            state["position"] += MARQUEE_STEP
            place_chunks()
            if state["position"] >= state["pixels"]:
                state["position"] = 1
                refresh_feed()
        except Exception as exc:
            debug_msg("BOTTOM_MARQUEE-scroll error: " + repr(exc), 1)
        root.after(10, scroll)

    refresh_feed()
    root.after(10, scroll)

# DEF generate playlist from folder
def playlist_generator(musicpath):

    # this code from https://thispointer.com/python-how-to-get-list-of-files-in-directory-and-sub-directories/
    # create a list of file and sub directories 
    # names in the given directory 

    debug_msg("PLAYLIST_GENERATOR-searching for music files...",1)
    if not os.path.isdir(musicpath):
        debug_msg("PLAYLIST_GENERATOR-music directory not found: " + musicpath,1)
        return []
    filelist = os.listdir(musicpath)
    allFiles = list()
    # Iterate over all the entries    
    for entry in filelist:
        # Create full path
        fullPath = os.path.join(musicpath,entry)
        # If entry is a directory then get the list of files in this directory 
        if os.path.isdir(fullPath):
            allFiles = allFiles + playlist_generator(fullPath)
        else:
            allFiles.append(fullPath)
    debug_msg(("PLAYLIST_GENERATOR-found " + str(len(allFiles))),1)
    return allFiles

# DEF play background music
def music_player(songNumber, playlist, musicpath):

    # make sure musicpath ONLY contains playable mp3 files. this does not check if files are valid and will crash if it tries to play something else

    if not playlist:
        debug_msg("MUSIC_PLAYER-no playable music files found",1)
    elif ((pygame.mixer.music.get_busy() == False) and (songNumber < len(playlist))):
        debug_msg(("MUSIC_PLAYER-playing song " + playlist[songNumber]),1)
        try:
            pygame.mixer.music.load(playlist[songNumber])
            pygame.mixer.music.play(loops = 0)
            songNumber = songNumber + 1
        except pygame.error as exc:
            debug_msg("MUSIC_PLAYER-unable to play song: " + str(exc),1)
            songNumber = songNumber + 1
    elif ((pygame.mixer.music.get_busy() == False) and (songNumber >= len(playlist))):
        debug_msg("MUSIC_PLAYER-playlist complete,re-shuffling... ",1)
        songNumber = 0
        random.shuffle(playlist)

    root.after(2000, music_player, songNumber, playlist, musicpath) # re-run every 2sec from program launch

# DEF Word Shortner 5000 
def word_short(phrase, length):
    
    # dictionary of shortened words
    dict = {                    
        "BECOMING" : "BCMG",
        "SCATTERED" : "SCTD",
        "PARTLY" : "PTLY",
        "SHOWER" : "SHWR",
        "CLOUDY" : "CLDY",
        "DRIZZLE" : "DRZLE",
        "FREEZING" : "FRZG",
        "THUNDERSHOWER" : "THNDSHR",
        "THUNDERSTORM" : "THNDSTM",
        "PRECIPITATION" : "PRECIP",
        "CHANCE" : "CHNCE",
        "DEVELOPING" : "DVLPNG",
        "WITH" : "W",
        "SHOWER" : "SHWR",
        "LIGHT" : "LT",
        "LIGHTNING" : "LTNG",
        "HEAVY" : "HVY",
        "BLOWING" : "BLWNG",
        "PERIODS" : "PDS",
        "FLURRIES" : "FLRYS"
    }
    
    phrase = phrase.upper() # convert to upper case for convenience and for later
    
    if len(phrase) > length:    # check if phrase is too long
        
        if phrase == "A MIX OF SUN AND CLOUD":  # just for this specific condition
            phrase = "SUN CLOUD MIX"
        
        for key, value in sorted(dict.items(), key=lambda item: len(item[0]), reverse=True):
            phrase = re.sub(r"\b" + re.escape(key) + r"(S?)\b", value + r"\1", phrase)
        if len(phrase) > length:
            phrase = re.sub(r"\s+OF\s+", " ", phrase)
        
        debug_msg(("WORD_SHORT-phrase shortened to " + phrase),2)        
        return phrase
        
    else:
        return phrase       # if length is fine, do nothing and send it back

# DEF debug messenger
def debug_msg(message, priority):

    debugmode = 1;
    # 0 = disabled
    # 1 = normal (priority 1)
    # 2 = verbose (priority 2)
    
    timestamp = 2;
    # 0 = no date/time - Why would you ever want this? Enjoy!
    # 1 = time only
    # 2 = date & time
    
    # date/time string data
    if (timestamp == 1):
        timestr = time.strftime("%H:%M.")
    elif (timestamp == 2):
        timestr = time.strftime("%Y%m%d-%H:%M.")
    else:
        timestr = ""
        
    # print debug message based on debug mode
    if ((debugmode > 0) and (priority <= debugmode)):
        line = timestr + prog + "." + ver + "." + message
        try:
            print(line)
        except UnicodeEncodeError:
            # file names / feed text may contain characters the console encoding can't show
            encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
            print(line.encode(encoding, "backslashreplace").decode(encoding))


def winnipeg_yesterday():
    return datetime.datetime.now(WINNIPEG_TIMEZONE).date() - datetime.timedelta(days=1)


def yesterday_value(name):
    if yesterday_observation_date != winnipeg_yesterday():
        return None
    return yesterday_observations.get(name, {}).get("value")


def weather_value(weather, section, default=""):
    try:
        item = weather.conditions.get(section)
        if not isinstance(item, dict):
            return default
        value = item.get("value")
        return default if value is None else value
    except (AttributeError, KeyError, TypeError):
        return default


def local_clock_hour(dt):
    return dt.strftime("%I:%M %p").lstrip("0")


def short_timezone(dt):
    name = dt.tzname()
    if name and len(name) <= 6:
        return name
    offset = dt.strftime("%z")
    return offset[:3] + ":" + offset[3:]


def resolve_display_font():
    try:
        installed = {name.lower() for name in tkfont.families(root)}
    except TclError:
        return "TkFixedFont"
    return next((name for name in DISPLAY_FONTS if name.lower() in installed), "TkFixedFont")


def resolve_clock_font():
    try:
        return CLOCK_FONT if CLOCK_FONT in tkfont.families(root) else "TkFixedFont"
    except TclError:
        return "TkFixedFont"


def fit_font(family, sample, max_width, max_height, weight="normal"):
    font = tkfont.Font(root=root, family=family, size=-max(1, int(max_height)),
                       weight=weight)
    while (font.measure(sample) > max_width or font.metrics("linespace") > max_height) and abs(font.cget("size")) > 1:
        font.configure(size=font.cget("size") + 1)
    return font

# ROOT main stuff

# setup root
root = Tk()
root.attributes('-fullscreen',True)
root.config(cursor="none", bg="green")
root.wm_title("wpg-weatherchan")
DISPLAY_FONT_FAMILY = resolve_display_font()
CLOCK_FONT_FAMILY = resolve_clock_font()
SCREEN_WIDTH = root.winfo_screenwidth()
SCREEN_HEIGHT = root.winfo_screenheight()
BAND_HEIGHT = max(1, round(SCREEN_HEIGHT * 205 / 960))
header = Frame(root, height=BAND_HEIGHT, width=SCREEN_WIDTH, bg="green")
header.place(x=0, y=0)

# Keep the title and clock within separate regions of the header.
header_inset = round(SCREEN_WIDTH * 0.09)
title_font = fit_font(DISPLAY_FONT_FAMILY, "ENVIRONMENT CANADA",
                      SCREEN_WIDTH * 0.46, BAND_HEIGHT * 0.55, weight="bold")
Title = Label(header, text="ENVIRONMENT CANADA", font=title_font, fg="white",
              bg="green", padx=0, pady=0, borderwidth=0)
Title.place(x=header_inset, rely=0.5, anchor="w")

clock_font = fit_font(CLOCK_FONT_FAMILY, "88" * 3, SCREEN_WIDTH * 0.30,
                      BAND_HEIGHT * 0.65)
colon_font = fit_font(DISPLAY_FONT_FAMILY, "::", SCREEN_WIDTH * 0.05,
                      clock_font.metrics("linespace") * 0.9)
clock_frame = Frame(header, bg="green")
clock_frame.place(x=SCREEN_WIDTH - header_inset, rely=0.5, anchor="e")
clock_digits = []
for index in range(3):
    if index:
        Label(clock_frame, text=":", font=colon_font, fg="white", bg="green",
              padx=0, pady=0, borderwidth=0).pack(side="left")
    digits = Label(clock_frame, text="88", font=clock_font, fg="white", bg="green",
                   padx=0, pady=0, borderwidth=0)
    digits.pack(side="left")
    clock_digits.append(digits)
debug_msg("ROOT-launching clock updater",1)
clock()

# use ECWeather to gather weather data, station_id is from the csv file provided with ECDada -- homepage: https://github.com/michaeldavie/env_canada

# group 1
ec_en_wpg = ECWeather(station_id='MB/s0000193', language='english')
ec_en_brn = ECWeather(station_id='MB/s0000492', language='english')
ec_en_thm = ECWeather(station_id='MB/s0000695', language='english')
ec_en_tps = ECWeather(station_id='MB/s0000644', language='english')
ec_en_chu = ECWeather(station_id='MB/s0000779', language='english')
ec_en_fln = ECWeather(station_id='MB/s0000015', language='english')
ec_en_ken = ECWeather(station_id='ON/s0000651', language='english')
ec_en_tby = ECWeather(station_id='ON/s0000411', language='english')

# group 2
ec_en_vic = ECWeather(station_id='BC/s0000775', language='english')
ec_en_van = ECWeather(station_id='BC/s0000141', language='english')
ec_en_edm = ECWeather(station_id='AB/s0000045', language='english')
ec_en_cal = ECWeather(station_id='AB/s0000047', language='english')
ec_en_ssk = ECWeather(station_id='SK/s0000797', language='english')
ec_en_reg = ECWeather(station_id='SK/s0000788', language='english')
ec_en_wht = ECWeather(station_id='YT/s0000825', language='english')

# group 3
ec_en_tor = ECWeather(station_id='ON/s0000458', language='english')
ec_en_otw = ECWeather(station_id='ON/s0000430', language='english')
ec_en_mtl = ECWeather(station_id='QC/s0000635', language='english')
ec_en_qbc = ECWeather(station_id='QC/s0000620', language='english')
ec_en_frd = ECWeather(station_id='NB/s0000250', language='english')
ec_en_hal = ECWeather(station_id='NS/s0000318', language='english')
ec_en_stj = ECWeather(station_id='NL/s0000280', language='english')

# create time check updated list for weather_udpdate
updt_tstp = [0,0,0,0]

# create string to store hour that weather was updated. Use this to show "forecast time" since ec_en_wpg.forecast_time always reports the same time!! Date is also weird
real_forecast_time = ""
real_forecast_date = ""

# Update Weather Information
debug_msg("ROOT-launching weather update",1)
weather_update(0) # update all cities

# Update all weather again on every hour from now on
debug_msg("ROOT-scheduling hourly weather updates",1)
root.after(ms_until_next_hour(datetime.datetime.now()), scheduled_weather_update)

# Middle Section (Cycling weather pages, every 30sec)
debug_msg("ROOT-launching weather_page",1)
PageColour = "#00006D" # blue
PageNum = 1
weather_page(PageColour, PageNum)

# Generate background music playlist
debug_msg("ROOT-launching playlist generator",1)
musicpath = os.environ.get("WPG_WEATHER_MUSIC", os.path.join(os.path.dirname(os.path.abspath(__file__)), "music"))
playlist = playlist_generator(musicpath) # generate playlist array
random.shuffle(playlist) # shuffle playlist
playlist = [path for path in playlist if os.path.splitext(path)[1].lower() in (".mp3", ".ogg", ".wav", ".flac")]

# Play background music on shuffle using pygame
debug_msg("ROOT-launching background music",1)
songNumber = 0
try:
    pygame.mixer.init()
    music_player(songNumber, playlist, musicpath)
except pygame.error as exc:
    debug_msg("MUSIC_PLAYER-mixer unavailable: " + str(exc),1)

# Bottom Scrolling Text (City of Winnipeg RSS Feed)
debug_msg("ROOT-launching bottom_marquee",1)
bottom_marquee()

# loop program  
root.mainloop()