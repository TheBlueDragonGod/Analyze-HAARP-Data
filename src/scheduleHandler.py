"""
Handles creating and formating schedules. These schedules are formated as follows:

MAIN SCHEDULE (Dictionary)
      +------------------------------------------------------------+
      | Key: datetime (Start)  -->  Value: DataFrame (Sub-Schedule) |
      +------------------------------------------------------------+
               |
               |       [Sub-Schedule 1: Pulses]
               +---> { 03:10:00 }: | Freq | Dur | Az | El | Type  |
               |                   |------|-----|----|----|-------|
               |                   | 689  | 0.5 | 0  | 15 | Pulse |
               |                   | ...  | ... | .. | .. | ...   |
               |                   | 9275 | 0.5 | 0  | 15 | Pulse |
               |
               |       [Sub-Schedule 2: Chirp]
               +---> { 03:10:30 }: | Freq | Dur | Az | El | Type  |
               |                   |------|-----|----|----|-------|
               |                   | 40   | 30  | 0  | 15 | Chirp |
               |                   | 9300 | 30  | 0  | 15 | Chirp |
               |
               |       [Sub-Schedule 3: Pulses (New Beam)]
               +---> { 03:11:00 }: | Freq | Dur | Az | El | Type  |
                                   |------|-----|----|----|-------|
                                   | 689  | 0.5 | 90 | 15 | Pulse |
                                   | ...  | ... | .. | .. | ...   |



The start time is the main thing I am basing my logic on. Everything is tied to a start time.
TODO: Add actual input logic to so I can have a nice UI
"""
# Import Libraries
from pathlib import Path
import pandas as pd
import numpy as np
import constants as CONSTANT
from datetime import datetime, timedelta

class ScheduleHandler:
    @staticmethod
    def defineNovember2025HAARPSchedule() -> list:
        # Scheduled
        # 2.8 MHz, Full Power, X-mode narrow beam, 40% duty cycle square wave
        # 30 seconds per schedule, alternate schedule over 5 HF beam positions 15 off zenith
        # Position A: azimuth 0
        # Position B: azimuth +90
        # Position C: azimuth +180
        # Position D: azimuth -90
        # Position E: vertical

        # Schedule 1 - 30 seconds of pulses
        # 689 Hz   - 0.5 second
        # 925 Hz   - 0.5 second
        # 1111 Hz  - 0.5 second
        # 1289 Hz  - 0.5 second
        # 1525 Hz  - 0.5 second
        # 1711 Hz  - 0.5 second
        # 1830 Hz - 0.5 second
        # 1889 Hz - 0.5 second
        # 1950 Hz - 0.5 second
        # 2005 Hz - 0.5 second
        # 2050 Hz - 0.5 second
        # 2065 Hz  - 0.5 second
        # 2089 Hz  - 0.5 second
        # 2125 Hz  - 0.5 second
        # 2171 Hz  - 0.5 second
        # 2185 Hz  - 0.5 second
        # 2239 Hz  - 0.5 second
        # 2311 Hz  - 0.5 second
        # 2725 Hz  - 0.5 second
        # 2911 Hz  - 0.5 second
        # 3089 Hz  - 0.5 second
        # 3325 Hz  - 0.5 second
        # 3511 Hz  - 0.5 second
        # 3689 Hz  - 0.5 second
        # 3925 Hz  - 0.5 second
        # 3985 Hz  - 0.5 second
        # 4161 Hz  - 0.5 second
        # 4111 Hz  - 0.5 second
        # 4185 Hz  - 0.5 second
        # 4239 Hz  - 0.5 second
        # 4289 Hz  - 0.5 second
        # 4525 Hz  - 0.5 second
        # 4711 Hz  - 0.5 second
        # 4889 Hz  - 0.5 second
        # 5125 Hz  - 0.5 second
        # 5311 Hz  - 0.5 second
        # 5489 Hz  - 0.5 second
        # 5725 Hz  - 0.5 second
        # 5911 Hz  - 0.5 second
        # 5985 Hz  - 0.5 second
        # 6139 Hz  - 0.5 second
        # 6089 Hz  - 0.5 second
        # 6169 Hz  - 0.5 second
        # 6261 Hz  - 0.5 second
        # 6325 Hz  - 0.5 second
        # 6511 Hz  - 0.5 second
        # 6689 Hz  - 0.5 second
        # 6925 Hz  - 0.5 second
        # 7111 Hz  - 0.5 second
        # 7289 Hz  - 0.5 second
        # 7525 Hz  - 0.5 second
        # 7711 Hz  - 0.5 second
        # 7889 Hz  - 0.5 second
        # 8125 Hz  - 0.5 second
        # 8311 Hz  - 0.5 second
        # 8485 Hz  - 0.5 second
        # 8725 Hz  - 0.5 second
        # 8911 Hz  - 0.5 second
        # 9139 Hz  - 0.5 second
        # 9275 Hz  - 0.5 second

        # Schedule 2
        # 30 seconds of a ramp
        # 40 Hz - 9300 Hz frequency time ramp

        # Example:
        # Position A: Schedule 1
        # Position A: Schedule 2
        # Position B: Schedule 1
        # Position B: Schedule 2
        # Position C: Schedule 1
        # Position C: Schedule 2
        # Position D: Schedule 1
        # Position D: Schedule 2
        # Position E: Schedule 1
        # Position E: Schedule 2.
        
        # This function returns a properly formatted list
        # with all the information properly formatted. Bellow
        # are the columns are defined below.
        # Frequency     : The frequency being played. If this is a linear
        #                   chirp, this frequency corresponds to either
        #                   the start or the stop.
        # Duration      : How long the pulse or chirp is played in seconds
        # Azimuth       : Azimuth angle. 0 corresponds to north and positive 
        #                   is clockwise. NaN when vertical
        # Elevation     : Elevation angle. 0 is straight up
        # Type          : Pulse or Chirp. If the played type is a chirp 
        #                   (aka ramp) The final dataframe will have two
        #                   rows. The first for the start frequency and the
        #                   second for the stop frequency.
        
        positionNames = ["Position A", "Position B", "Position C", "Position D", "Position E"]
        elevation = [15, 15, 15, 15, 0]
        azimuth = [0, 90, 180, -90, 0]
        dataType = ["Pulse", "Linear Chirp"]
        pulseFrequencies = [ # In Hz;
            689, 925, 1111, 1289, 1525, 1711, 1830, 1889, 1950, 2005, 
            2050, 2065, 2089, 2125, 2171, 2185, 2239, 2311, 2725, 2911, 
            3089, 3325, 3511, 3689, 3925, 3985, 4161, 4111, 4185, 4239, 
            4289, 4525, 4711, 4889, 5125, 5311, 5489, 5725, 5911, 5985, 
            6139, 6089, 6169, 6261, 6325, 6511, 6689, 6925, 7111, 7289, 
            7525, 7711, 7889, 8125, 8311, 8485, 8725, 8911, 9139, 9275]
        chirpStartFrequency = 40
        chirpStopFrequency = 9300
        
        timePerPulse = 0.5 # seconds
        timePerChirp = 30 # seconds
        
        # Columns
        columns = ["Frequency", "Duration", "Azimuth", "Elevation", "Type"]
        
        # From here, I need to build logic that connects the above information,
        # which can be collected from the user, and turn it into the nicely formatted 
        # list of dicts bellow.
        
        # Build the Positions
        positions = [
            {"Position": positionNames[0], "Azimuth": azimuth[0], "Elevation": elevation[0]},
            {"Position": positionNames[1], "Azimuth": azimuth[1], "Elevation": elevation[1]},
            {"Position": positionNames[2], "Azimuth": azimuth[2], "Elevation": elevation[2]},
            {"Position": positionNames[3], "Azimuth": azimuth[3], "Elevation": elevation[3]},
            {"Position": positionNames[4], "Azimuth": azimuth[4], "Elevation": elevation[4]}
        ]
        
        rows = []
        
        for position in positions:  
            for type in dataType:
                if type == "Pulse":
                    for pulse in pulseFrequencies:
                        row = {
                            "Frequency": pulse,
                            "Duration": timePerPulse,
                            "Position": position["Position"],
                            "Azimuth": position["Azimuth"],
                            "Elevation": position["Elevation"],
                            "Type": type}
                        rows.append(row)
                        
                elif type == "Linear Chirp":
                    row = {
                        "Frequency": chirpStartFrequency,
                        "Duration": timePerChirp,
                        "Position": position["Position"],
                        "Azimuth": position["Azimuth"],
                        "Elevation": position["Elevation"],
                        "Type": type}
                    rows.append(row)
                    row = {
                        "Frequency": chirpStopFrequency,
                        "Duration": timePerChirp,
                        "Position": position["Position"],
                        "Azimuth": position["Azimuth"],
                        "Elevation": position["Elevation"],
                        "Type": type}
                    rows.append(row)
                    
                    
        # Takes the main schedule and breaks it up into it's subschedules.
        # Each key is a timestamp of when the subschedule starts
        # Only returns a list as of now :/
        return ScheduleHandler.defineSubSchedule(pd.DataFrame(rows, columns = columns), CONSTANT.scheduleStartTime)
    
    @staticmethod
    def defineSubSchedule(mainSchedule:pd.DataFrame, startTime:datetime) -> dict:
        # Grab the schedule types. This is used to determine the start and stop of sub schedules.
        types = mainSchedule["Type"]
        
        # Define a function to check if there is a change in the schedule
        changeInSchedule = lambda i, types: types.loc[i] != types.loc[i-1]
        
        # Grab all the index values for where the schedule changes        
        indexes = [i for i in range(1, mainSchedule.shape[0]) if changeInSchedule(i, types)]
        indexes.insert(0,0) # Add starting index
        indexes.append(len(types)) # Add stoping index
        
        # Break the schedule into sub schedules (Pulse and Chirp)
        numberOfSubSchedules = len(indexes)-1
        rawSchedules = [0]*numberOfSubSchedules # Pre allocate
        
        # Break main schedule into the sub schedules and store into schedules
        for i in range(numberOfSubSchedules):
            rawSchedules[i] = mainSchedule.iloc[indexes[i]:indexes[i+1], :].reset_index(drop=True)
        
        # Turn the list of schedules into a dictionary with each key being the start time of the schedule
        schedules = {}
        for schedule in rawSchedules:
            schedules[startTime] = schedule
            # Check if we are dealing with a chirp (which has duplicate duration rows)
            if (schedule["Type"] == "Linear Chirp").any():
                actual_duration = schedule["Duration"].iloc[0] # Just take 30, not 30+30
            else:
                actual_duration = schedule["Duration"].sum() # Sum all 0.5s pulses
                
            startTime = startTime + timedelta(seconds=actual_duration)
        
        # Mabye make this a dict where each key is the start time of the sub schedule??? Maybe?
        # Might not need too. We will see. Might be enough to know the start of the whole schedule
        # and calculate the start of each subschedule on the fly.
        # Fuck, I needed to :(
        
        return schedules
    
    def subScheduleStopTime(subSchedule:pd.DataFrame, startTime:datetime) -> datetime:
        # Handle each schedule type. Pulse and chirps store duration differently.
        # I need to convert data frames to numpy arrays and index at zero to grab the first item in the column quickly.
        # I'm worried that resetting the index will be slow for larger data projects.
        durations = subSchedule["Duration"].to_numpy()
        if subSchedule["Type"].to_numpy()[0] == "Pulse":
            subScheduleStopTime = startTime + timedelta(seconds = np.sum(durations))
        elif subSchedule["Type"].to_numpy()[0] == "Linear Chirp":
            subScheduleStopTime = startTime + timedelta(seconds = durations[0])
            
        return subScheduleStopTime
            
        
        
# STRICTLY FOR TESTING
if __name__ == "__main__":
    schedule = ScheduleHandler.defineNovember2025HAARPSchedule()
    print(schedule)
    subSchedules = ScheduleHandler.defineSubSchedule(schedule)
    print(subSchedules)