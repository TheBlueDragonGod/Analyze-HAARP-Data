"""
This function is to hold all the functions that need to touch the data directly.
However, these functions don't do a whole lot of math. These are more formatting functions
that need to have the data for some reason.
Or they contain DSP functions and are just a level of abstraction.
This allows me to call "simple" functions in main to analyze the data.
"""

import pandas as pd
import numpy as np
from scipy import signal
from pathlib import Path
from datetime import datetime, timedelta
import matlab_bridge as mb
import constants as CONSTANT

from scheduleHandler import ScheduleHandler as sh
from fileHandler import FileHandler as fh
from TimeArray import TimeArray
from DSP import DSP
import re

# This file handles all the functions that touch the data

class DataHandler:
    def grabRelevantData(scheduleStartTime:datetime, scheduleStopTime:datetime, dataFilePath: Path) -> pd.DataFrame:
        # A function that given a schedule and a directory, will return all the relevant data.
        # It does this by parsing the schedule for time stamps and constructing a time range 
        # for all the data that it needs. Then, it parses through all the folders and locates
        # the files that may contain relevant data. The files need to be named following the 
        # WALDO format. The returned data will be a data frame.
        
        # Get a list of all the relevant files and their paths
        # relatedFiles = DataHandler.getAllRelatedFiles(scheduleStartTime, scheduleStopTime, dataFilePath)
        
        # Grabs all the .mat files in the directory
        
        print("Sorting through files.. ", end = "")
        
        files = fh.grabAllFilePairs(dataFilePath)
         
        # Open all data and stick together
        # It is worth noting that the code bellow only works if the related files is sorted with respect to time
        # currentCursor = scheduleStartTime # Initialize the Cursor
        startTime = None # Initialize the start time variable to keep track of when the overall data starts to be collected.
        fs = fh.loadSpecificMatFileVariable(files[0], "Fs") # Sampling Frequency
        allData = np.full(int(round((scheduleStopTime - scheduleStartTime).total_seconds() * fs)), np.nan) # Initialize the data variable to store relevant data points.
        
        allDataStartIndex = 0 # Keep track of my indexes for appending to allData
        readStopTime = None
        # Index by two as each file comes with a pair.
        for i in range(1, len(files), 2):
            NSFile = files[i-1]
            EWFile = files[i]
            filefs = fh.loadSpecificMatFileVariable(EWFile, "Fs")
            if filefs != fs:
                print("WARNING! File fs not constant!")
            timeStamps = fh.getFileStartAndStop(EWFile)
            fileStartTime = timeStamps["Start Time"]
            fileStopTime = timeStamps["Stop Time"]
            
            # Check if file ends before our requested time
            if fileStopTime <= scheduleStartTime:
                continue # Skip file
            
            # Check if file starts after the requested time. If so, we are done!
            if fileStartTime >= scheduleStopTime:
                break # Break, we are done
            
            # # Check if the file starts after the cursor. If it does, we have a gap of data
            # if fileStartTime > currentCursor:                
            #     # Move cursor to the start of this file
            #     currentCursor = fileStartTime
                
            # # Grab the start time of the first instance of collected data
            # if startTime == None:
            #     offset = (scheduleStartTime - currentCursor).total_seconds() # Starting offset if my files only start after requested time
            #     startTime = currentCursor
              
            # # Now, determine what we need from the current file
            # readStartTime = currentCursor
            # offset = (readStartTime - fileStartTime).total_seconds()
            # startIndex = int(round(offset*fs))
            
            # readStopTime = min(fileStopTime, scheduleStopTime)
            # durationToRead = (readStopTime - readStartTime).total_seconds()
            # samplesToRead = int(round(durationToRead * fs))
            # stopIndex = startIndex + samplesToRead
            
            # # Load the file
            # fileData = fh.loadSpecificMatFileVariable(file, "data")
            
            # # Cut out the segment
            # segment = fileData[startIndex:stopIndex]
            
            # if len(segment) < 1:
            #     pass
            
            # # Add segment to all the data
            # allDataStopIndex = allDataStartIndex + samplesToRead
            # allData[allDataStartIndex:allDataStopIndex] = segment
            # allDataStartIndex = allDataStopIndex
                
            # # Move the cursor to the end of the file
            # currentCursor = readStopTime
            
            # Calculate start and stop that needs to be read from file
            readStartTime = max(scheduleStartTime, fileStartTime)
            readStopTime = min(fileStopTime, scheduleStopTime)
            
            # Sanity check, skip the file if start passes stop or they are equal
            if readStartTime >= readStopTime:
                continue
            
            # Do some math for how many samples will need to be collected from the file
            offset = (readStartTime - fileStartTime).total_seconds()
            durationToRead = (readStopTime - readStartTime).total_seconds()
            samplesToRead = int(round(durationToRead * fs))
            
            # Calculate the start and stop indexes
            startIndex = int(round(offset*fs))
            stopIndex = startIndex + samplesToRead
            
            # Calculate where to place the data in the overall data variable
            globalOffset = (readStartTime - scheduleStartTime).total_seconds()     
            allDataStartIndex = int(round(globalOffset * fs))   
            allDataStopIndex = allDataStartIndex + samplesToRead
            
            # Grab the data and pull out the segment
            # NSFileData = fh.loadSpecificMatFileVariable(NSFile, "data")
            # EWFileData = fh.loadSpecificMatFileVariable(EWFile, "data")
            
            rxLat = fh.loadSpecificMatFileVariable(NSFile, "latitude")
            rxLon = fh.loadSpecificMatFileVariable(NSFile, "longitude")
            # SO! APPARENTLY! THE LAT AND LON CAN MAYBE SOMETIMES GET LOADED IN AS
            # ASCII NUMBERS INSTEAD OF JUST A VALUE. NOT ALWAYS! BRUUUUUHHHH
            if type(rxLat) != float:
                # Convert ASCII to text. this will be in a Degree, Minute, Second, format
                # Example: 'N 62d36'44.1"'
                lat = ""
                for item in rxLat:
                    lat += chr(item)

                # Break into Degree, Minute, Second
                parts = re.findall(r"\d+\.?\d*", lat)
                parts = [float(p) for p in parts]

                # Convert to a single decimal number for lat and lon
                dd = parts[0] + (parts[1] / 60) + (parts[2] / 3600)
    
                # Negate the value if it's South or West
                if 'S' in lat or 'W' in lat:
                    dd *= -1

                rxLat = dd

            if type(rxLon) != float:
                # Convert ASCII to text. this will be in a Degree, Minute, Second, format
                # Example: 'N 62d36'44.1"'
                lon = ""
                for item in rxLon:
                    lon += chr(item)

                # Break into Degree, Minute, Second
                parts = re.findall(r"\d+\.?\d*", lat)
                parts = [float(p) for p in parts]

                # Convert to a single decimal number for lat and lon
                dd = parts[0] + (parts[1] / 60) + (parts[2] / 3600)
    
                # Negate the value if it's South or West
                if 'S' in lon or 'W' in lon:
                    dd *= -1

                rxLon = dd


            # TODO Technically, this is the cordinates of HAARP. This is techncially wrong as the HF antenna is launched at an angle
            txLat = CONSTANT.HAARPLat
            txLon = CONSTANT.HAARPLon
            
            combinedData = DSP.digitallyRotate(fh.loadSpecificMatFileVariable(NSFile, "data"), fh.loadSpecificMatFileVariable(EWFile, "data"), rxLat, rxLon, txLat, txLon)
            segment = combinedData[startIndex:stopIndex]
            
            if len(segment) == 0 or np.isnan(segment).any():
                pass
            
            # Verify there were no rounding errors and the segment is good.
            if len(segment) == (allDataStopIndex - allDataStartIndex):
                allData[allDataStartIndex:allDataStopIndex] = segment
                
            # Store the initial time we grabbed.
            if startTime == None:
                startTime = readStartTime
                print("Some files have data! Grabing relevant data... ", end = "")
            
        # Grab to stop time of the collected data
        stopTime = readStopTime
        
        return allData, startTime, stopTime, fs
    # ---------------------------------------------------------------------------------------------------------------
    @staticmethod
    def getAllRelatedFiles(scheduleStartTime:datetime, scheduleStopTime:datetime, dataFileDirectory: Path) -> list:
        # Grabs related files to the main schedule based on the time stamps.
        # Returns a list of file directories.
        # Relevent File name structure
        # Filename: XXYYMMDDHHMMSS_ACC.mat

        # XX – Station ID
        # YY – Year
        # MM — Month
        # DD — Day
        # HH — Hour
        # MM — Minute
        # SS — Second
        # A — Sampling rate. 0 for 100 kHz sampled data (VLF), 1 for 1 MHz sampled data (LF), 2 for 25 kHz sampled data (Siple station experiment).
        # CC — 00 for N/S channel, 01 for E/W channel
        
        if not dataFileDirectory.is_dir():
            print(f"Error: Failed to find files as the given directory is not valid.\n\t-> {dataFileDirectory}")
            return None
        
        # Grabs all the .mat files in the directory
        allFiles = [item for item in dataFileDirectory.glob('*.mat') if item.is_file()]
        
        # Starts sorting through the .mat files and grab the ones with relevant data
        relevantFiles = []
        for file in allFiles:
            fileTimes = fh.getFileStartAndStop(file)
            
            if fileTimes["Start Time"] > scheduleStopTime or fileTimes["Stop Time"] < scheduleStartTime:
                continue # Skip this file
            
            relevantFiles.append(file)
            
        return relevantFiles
    # ---------------------------------------------------------------------------------------------------------------
    @staticmethod
    def pullOutNans(data:np.ndarray) -> np.ndarray:
        maskOfNans = np.isnan(data)
        
        # If array has no nans, return it as is
        # If the mask is all false, then there are no nans
        if maskOfNans.any() == False:
            return data
            
        # Otherwise, it has nans. Pop them out. This will shrink the data.
        return data[~maskOfNans]
    # ---------------------------------------------------------------------------------------------------------------
    @staticmethod
    def zeroNans(data:np.ndarray) -> np.ndarray:
        return np.nan_to_num(data)
    # ---------------------------------------------------------------------------------------------------------------
    @staticmethod
    def extractAmpsAndFreqsBasedOnSchedule(data:np.ndarray, globalStartTime, schedule, fs):
        # Extract the sferics
        data = DSP.blankSferics(data)
        
        # Cast data to my custom TimeArray
        data = TimeArray(data, globalStartTime, fs)
        
        # Assumes pulses are played after one another and that they can be played immediately.
        # Extracts the amplitude at each frequency
        if schedule["Type"].iloc[0] == "Pulse":
            
            amps = np.full(schedule.shape[0], np.nan)
            freqs = np.full(schedule.shape[0], np.nan)
            pulseStart = globalStartTime
            for i in range(schedule.shape[0]):
                pulseStop = pulseStart + timedelta(seconds = schedule.at[i, "Duration"])
                if schedule.at[i, "Frequency"] != 0:  # Skip 0 frequency. I'm using this to denote no pulse being played.
                    amps[i] = DSP.amplitudeOfPulseAcrossData(data[pulseStart:pulseStop], schedule.at[i, "Frequency"], fs)
                    freqs[i] = schedule.at[i, "Frequency"]
                pulseStart = pulseStop
            
            # Pull any Nans out. These would be left from empty pulses
            amps  = amps [~np.isnan(amps)]
            freqs = freqs[~np.isnan(freqs)]

        elif schedule["Type"].iloc[0] == "Linear Chirp":
            pulseStart = globalStartTime
            pulseStop = pulseStart + timedelta(seconds = schedule.at[0, "Duration"])
            freqs, amps = DSP.amplitudeOfChirpAcrossData(data[pulseStart:pulseStop], schedule.at[0, "Frequency"], schedule.at[1, "Frequency"], fs)

        # I would like to have the frequencies and the amplitude values be in order
        # from smallest to largest. This will make it easier to plot and analyze later.
        sortedIndices = np.argsort(freqs)
        freqs = freqs[sortedIndices]
        amps = amps[sortedIndices]
        
        return freqs, amps
    # ---------------------------------------------------------------------------------------------------------------
    @staticmethod
    def validateEachSubSchedule(mainSchedule:dict, data:np.ndarray, globalStartTime, globalStopTime):
        # WOW! This is a facinatingly awful way to do this... I musta been quite sleepy
        validSubSchedules = {}
        for subScheduleStartTime in mainSchedule.keys():
            subScheduleStopTime = sh.subScheduleStopTime(mainSchedule[subScheduleStartTime], subScheduleStartTime)
            
            # Check if data exists
            if (np.isnan(data[subScheduleStartTime:subScheduleStopTime])).any():
                validSubSchedules[subScheduleStartTime] = False
                continue
            
            # Check if schedule time falls within loaded data time
            if subScheduleStartTime >= globalStopTime:
                validSubSchedules[subScheduleStartTime] = False
                continue

            if subScheduleStartTime < globalStartTime:
                validSubSchedules[subScheduleStartTime] = False
                continue

            if subScheduleStopTime <= globalStartTime:
                validSubSchedules[subScheduleStartTime] = False
                continue

            if subScheduleStopTime > globalStopTime:
                validSubSchedules[subScheduleStartTime] = False
                continue

            # If valid
            validSubSchedules[subScheduleStartTime] = True
            
        # Pop out invalid subschedules. 
        invalidSubSchedules = {}
        for subScheduleStartTime in list(validSubSchedules.keys()):
            if validSubSchedules[subScheduleStartTime] == False:
                invalidSubSchedules[subScheduleStartTime] = validSubSchedules.pop(subScheduleStartTime, None)

        validStartTimes = list(validSubSchedules.keys())
        invalidStartTimes = list(invalidSubSchedules.keys())
        
        return validStartTimes, invalidStartTimes
   
    # ---------------------------------------------------------------------------------------------------------------
    # ---------------------------------------------------------------------------------------------------------------
    # ---------------------------------------------------------------------------------------------------------------
    # ---------------------------------------------------------------------------------------------------------------