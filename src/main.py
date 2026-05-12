# Author Gabriel da Silva
# Purpose: Code to analyze ELF and VLF data generated using HAARP.
'''
The code takes a folder directory containing data 
The data files can be either collected matlab scripts (.mat) created following the
WALDO format described here: https://waldo.world/description-of-data/

The code then analyzes the data based on some defined schedule
The output is general plots along with data files and numbers

NOTE: Most of my logic relies on using the date time objects as index values.
Calculate time stamps for every action
Sort based on these timestamps
Then begin processing based on these timestamps
'''
#%% Import my custom files
import constants as CONSTANT
from scheduleHandler import ScheduleHandler
from dataHandler import DataHandler
from plottingHandler import PlottingHandler
from fileHandler import FileHandler
from TimeArray import TimeArray
from DSP import DSP

# Import general libraries
from pathlib import Path
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
import traceback
import sys

import matlab_bridge as mb

#%% =======================================================================================================
def main():
    # At the end of the day, we want the following information from the data files. This is the end goal.
    # Resonate Frequencies at locations and time
    columns = ["Date", "Time (UTC)", "Location", "Schedule", "1st Resonate Frequency (kHz)", 
                                            "2nd Resonate Frequency (kHz)", "3rd Resonate Frequency (kHz)"]
    res_freqs = pd.DataFrame([], columns = columns)

    # FORMAT DATA
    # Taking the data I do have in combination with the information I already know to put the data
    # in an easier to process format.
    # Locate Files
    # I will use the constants for this for now. I would 
    # like to implement a directory searcher or something like that
    # eventually.

    # Select Schedule to Process the Files
    # this will be a processed list of data frames. Each data frame will be
    CONSTANT.mainSchedule = ScheduleHandler.defineNovember2025HAARPSchedule()
    subScheduleStartTimes = list(CONSTANT.mainSchedule.keys())
    print("Schedule defined.")

    # Grab Relevant Data corresponding to the schedule
    data, globalStartTime, globalStopTime, CONSTANT.fs = DataHandler.grabRelevantData(CONSTANT.scheduleStartTime, CONSTANT.scheduleStopTime, CONSTANT.DATAFILEPATH)
    
    # Convert into my custom Time Array to allow for time indexing.
    data = TimeArray(data, globalStartTime, CONSTANT.fs)
    # TODO: Look into just using numpy time stuff. I learned after doing all this that numpy just HAS time stuff it can do... Certified BRUH

    # Plot the Initial Data
    # if CONSTANT.DEBUG: PlottingHandler.plotBasicSpectrogram(data, CONSTANT.fs, "Full November Data Initial Plot Python")
    # PlottingHandler.plotBasicSpectrogram(data, CONSTANT.fs, "CH Spectrogram November 20 from 3-10 to 3-14")
    print("Relevant Data Collected...")

    # Check for missing data. Mark them as incomplete. Incomplete sections will be skipped in future sections as
    # Missing data will cause significant issues.
    validStartTimes, invalidStartTimes = DataHandler.validateEachSubSchedule(CONSTANT.mainSchedule, data, globalStartTime, globalStopTime)
    print("Validated each subschedule. Processing only valid data...")

    # For expirementing: datetime.datetime(2025, 11, 20, 3, 12, 53) is the start of invalid data
    #                    datetime.datetime(2025, 11, 20, 3, 12, 54, 999990) is the end.

    # Add the missing data to the res_freqs DataFrame and mark them as Invalid. Allows the user
    # to reference an exact time and check for issues.
    # INVALID DATA
    for startTime in invalidStartTimes:
        try:
            row_entry = {}

            subSchedule = CONSTANT.mainSchedule[startTime]

            # Get stop time
            stopTime = ScheduleHandler.subScheduleStopTime(subSchedule, startTime)
            
            # Define the base plot name
            basePlotName = f"{startTime.strftime('%Y-%m-%d_%H-%M-%S')}_{subSchedule.at[0, 'Type']}_Invalid"

            # Grab the data folder name to use as a distinguisher
            file_channel = str(CONSTANT.DATAFILEPATH.name)[0:2]
            
            # Plotting
            print("Plotting...")
            PlottingHandler.plot_basic_spectrogram(data[startTime:stopTime], CONSTANT.fs, file_channel + basePlotName)
            print("Plotted.")

            # Append resonate frequency data to our resenate frequency table to be saved
            row_entry[columns[0]] = startTime.strftime('%Y-%m-%d') # Date
            row_entry[columns[1]] = startTime.strftime('%H:%M:%S') # Time (UTC)
            row_entry[columns[2]] = file_channel # Location
            row_entry[columns[3]] = subSchedule.at[0, 'Type'] # Schedule
            row_entry[columns[4]] = "Invalid" # 1st Resonate Frequency
            row_entry[columns[5]] = "Invalid" # 2nd Resonate Frequency
            row_entry[columns[6]] = "Invalid" # 3rd Resonate Frequency

            res_freqs.loc[len(res_freqs)] = row_entry
            
        except KeyboardInterrupt:
            print("\nManual stop detected. Exiting loop...")
            mb.stopEngine()
            sys.exit(0)
            
        except Exception as e:
            print(f"\nERROR processing schedule at {startTime}:")
            print(f"Details: {e}")
            traceback.print_exc()
            # Append resonate frequency data to our resenate frequency table to be saved
            row_entry[columns[0]] = startTime.strftime('%Y-%m-%d') # Date
            row_entry[columns[1]] = startTime.strftime('%H:%M:%S') # Time (UTC)
            row_entry[columns[2]] = file_channel # Location
            row_entry[columns[3]] = subSchedule.at[0, 'Type'] # Schedule
            row_entry[columns[4]] = "ERROR" # 1st Resonate Frequency
            row_entry[columns[5]] = "ERROR" # 2nd Resonate Frequency
            row_entry[columns[6]] = "ERROR" # 3rd Resonate Frequency

            res_freqs.loc[len(res_freqs)] = row_entry
            continue

    # DONE FORMATTING
    # I now have a data variable that correspponds to my requested time window. I have a schedule variable that contains the
    # format of the expirement. And finally I have a list of the valid and invalid sub schedules. TIME TO PROCESS!

    # Process Valid Data.
    for startTime in validStartTimes:
        try:
            row_entry = {}
            # Define the schedule
            subSchedule = CONSTANT.mainSchedule[startTime]
            stopTime = ScheduleHandler.subScheduleStopTime(subSchedule, startTime)
            
            # Define the base plot name for the current subschedule
            basePlotName = f"{startTime.strftime('%Y-%m-%d_%H-%M-%S')}_{subSchedule.at[0, 'Type']}"

            # Grab the data folder name to use as a distinguisher
            file_channel = str(CONSTANT.DATAFILEPATH.name)[0:2]
            
            # Extract the subschedule and normalize
            subScheduleData = DSP.normalize(data[startTime:stopTime])
            print("Normalized.")
            
            # Humstractor. Extract noise.
            subScheduleData = DSP.extractHum(subScheduleData, CONSTANT.fs)
            if CONSTANT.DEBUG: PlottingHandler.plot_basic_spectrogram(subScheduleData, CONSTANT.fs, f"{basePlotName}_Humstracted", False)
            print("Hum extracted from data.")

            # Resample.
            subScheduleData = DSP.resample(subScheduleData, CONSTANT.fs, CONSTANT.resampleFrequency)
            if CONSTANT.DEBUG: PlottingHandler.plot_basic_spectrogram(subScheduleData, CONSTANT.resampleFrequency, f"{basePlotName}_Resampled", False)
            print("Data Resampled.")

            # Process
            # Pull Frequency Data out based on Schedule
            # Raw Data, Main Schedule -> Frequency and Amplitude Over Time
            freqs, amps = DataHandler.extractAmpsAndFreqsBasedOnSchedule(subScheduleData, globalStartTime, subSchedule, CONSTANT.resampleFrequency)
            amps = DSP.normalize(amps) # normalize the amplitude of the frequencies
            sorted_indices = np.argsort(freqs) # Sort the freqs for plotting later.
            freqs = freqs[sorted_indices]
            amps = amps[sorted_indices]

            print("Amplitude and Frequencies extracted.")

            # Smoothen the Amplitude Curve
            # This smoothing is important as the data is relitivly noisy
            # This noise will mess with the peak finder later
            # Thus, I am applying a low pass butterworth filter to filter out
            # the higher frequency noise. I know the noise is high frequency 
            # because I looked at an FFT of the amps vs freqs plot.
            # The pulse data is already very clean, 
            # so I am knowingly skipping filtering it
            if CONSTANT.SMOOTH_CURVES and subSchedule.at[0, 'Type'] != "Pulse":
                amps = DSP.apply_zero_phase_lowpass_filter(amps, 2, 20e3)

            # Extract the three main peaks
            # We know there will be roughly 3 peaks located around 2kHz, 4kHz, and 6kHz
            # Thus, I will knowingly search for peaks seperated by around 1.5kHz
            # Also, I know that there is noise at lower frequencies. 
            # So strictly for the search. I'm dropping all data bellow 1kHz
            start_idx = np.argmin(np.abs(freqs - 1000))
            freqs_per_sample = (np.max(freqs) - np.min(freqs)) / len(freqs)
            samples_between_peaks = int(np.round(1500 / freqs_per_sample))
            peak_locations = DSP.peakDetect(amps[start_idx:], samplesBetweenPeaks=samples_between_peaks) + start_idx
            # Since I cut the start of the data, I need to adjust the indexes for the main array.
            
            # Plotting
            print("Plotting...")
            PlottingHandler.plot_basic_spectrogram(subScheduleData, CONSTANT.resampleFrequency, file_channel + basePlotName)
            PlottingHandler.plot_basic_interactable_spectrogram(subScheduleData, CONSTANT.resampleFrequency, file_channel + basePlotName)
            # PlottingHandler.plot_line(freqs, amps, x_label = "Freqs (Hz)", title = basePlotName, filename = str(CONSTANT.PLOTDIRECTORY / (basePlotName + "_Freqs_vs_Amps" + ".png")))
            peaks = [f"{float(np.round(freqs[peak]))/1e3:.3f} kHz" for peak in peak_locations] # Define the legend for plotting
            points_to_mark = np.array([[freqs[peak], amps[peak]] for peak in peak_locations])
            PlottingHandler.plot_line_with_marked_points(freqs, amps, points_to_mark, legend = peaks, x_label = "Freqs (Hz)", title = file_channel + basePlotName, filename = str(CONSTANT.PLOTDIRECTORY / (file_channel + basePlotName + "_Freqs_vs_Amps" + ".png")))
            print("Plotted.")

            # Save to a csv file
            to_save = {
                "freqs": freqs,
                "amps": amps,
                "peaks": peak_locations,
                "legend": peaks
            }
            to_save = pd.DataFrame({key: pd.Series(value) for key, value in to_save.items()}) # Compress data into a Pandas variable
            to_save.to_csv(CONSTANT.PROCESSEDFILES / (file_channel + basePlotName + ".csv"), index = False)


            # Append resonate frequency data to our resenate frequency table to be saved
            row_entry[columns[0]] = startTime.strftime('%Y-%m-%d') # Date
            row_entry[columns[1]] = startTime.strftime('%H:%M:%S') # Time (UTC)
            row_entry[columns[2]] = file_channel # Location
            row_entry[columns[3]] = subSchedule.at[0, 'Type'] # Schedule
            row_entry[columns[4]] = peaks[0] # 1st Resonate Frequency
            row_entry[columns[5]] = peaks[1] # 2nd Resonate Frequency
            row_entry[columns[6]] = peaks[2] # 3rd Resonate Frequency

            res_freqs.loc[len(res_freqs)] = row_entry
            
        except KeyboardInterrupt:
            print("\nManual stop detected. Exiting loop...")
            mb.stopEngine()
            sys.exit(0)
            
        except Exception as e:
            print(f"\nERROR processing schedule at {startTime}:")
            print(f"Details: {e}")
            traceback.print_exc()
            # Append resonate frequency data to our resenate frequency table to be saved
            row_entry[columns[0]] = startTime.strftime('%Y-%m-%d') # Date
            row_entry[columns[1]] = startTime.strftime('%H:%M:%S') # Time (UTC)
            row_entry[columns[2]] = file_channel # Location
            row_entry[columns[3]] = subSchedule.at[0, 'Type'] # Schedule
            row_entry[columns[4]] = "ERROR" # 1st Resonate Frequency
            row_entry[columns[5]] = "ERROR" # 2nd Resonate Frequency
            row_entry[columns[6]] = "ERROR" # 3rd Resonate Frequency

            res_freqs.loc[len(res_freqs)] = row_entry
            continue

    res_freqs.to_csv(CONSTANT.PROCESSEDFILES / (file_channel + globalStartTime.strftime('%Y-%m-%d') + " " + globalStartTime.strftime('%H-%M-%S') + " to " + globalStopTime.strftime('%H-%M-%S') + " Analyzed Res Freqs" + ".csv"), index = False)

#%% =======================================================================================================
# Define Data Paths
data_files = [Path(r"C:\Scripts\Analyze HAARP Data\November 2025\LF - SM4TS2 - 26456"),
                Path(r"C:\Scripts\Analyze HAARP Data\November 2025\KT - SM4TS1 - 27188"),
                Path(r"C:\Scripts\Analyze HAARP Data\November 2025\Chistochina")]

# Define Start and Stop Time of our schedule
times = [[datetime(2025, 11, 20, 3, 10, 00), datetime(2025, 11, 20, 3, 14, 30)],
        [datetime(2025, 11, 20, 6, 5, 00), datetime(2025, 11, 20, 6, 9, 30)]]

#%%
# Analyze everything
for data_file in data_files:
    for time in times:
        CONSTANT.DATAFILEPATH = data_file
        CONSTANT.scheduleStartTime = time[0]
        CONSTANT.scheduleStopTime = time[1]
        main()
        
#%%
# Analyze only Chistochina
for time in times:
    CONSTANT.DATAFILEPATH = data_files[-1]
    CONSTANT.scheduleStartTime = time[0]
    CONSTANT.scheduleStopTime = time[1]
    main()

#%%
# Analyze only LF
for time in times:
    CONSTANT.DATAFILEPATH = data_files[0]
    CONSTANT.scheduleStartTime = time[0]
    CONSTANT.scheduleStopTime = time[1]
    main()

#%%
# Analyze only KT
for time in times:
    CONSTANT.DATAFILEPATH = data_files[1]
    CONSTANT.scheduleStartTime = time[0]
    CONSTANT.scheduleStopTime = time[1]
    main()

mb.stopEngine()