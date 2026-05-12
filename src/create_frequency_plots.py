# %%
import pandas as pd
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt
from datetime import datetime
import constants as CONSTANT
import re # I'm learning how this works!!! YAY!

# %% Get all the csv files in the data directory
path_to_data = Path(r"C:\Scripts\Analyze HAARP Data\ProcessedData")
list_of_csv_files = pd.Series(list(path_to_data.glob("*.csv")))

# %% 
# Create data variable for plotting
# HARDCODED index values. Gotten from inspection
index_of_files_to_overlap = pd.Series([0, 1])

# Start of Code
files_to_overlap = list_of_csv_files[index_of_files_to_overlap]
data = []
keys = ["freqs", "amps", "peaks", "legend"]

# Define the Regex pattern I am looking for
# The \d is the number indicator
# The ?P<date> junk is a human readable marker that allows me to index 
# the found patterns later in a human readable way
pattern = re.compile(r"(?P<date>\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2})")

for file in files_to_overlap:
    df = pd.read_csv(file)

    file_channel = file.name[0:2]

    # Parse the file name for information. Things like station, schedule type, time
    # Find the File Type
    if "Pulse" in file.name:
        file_type = "Pulse"
    elif "Linear Chirp" in file.name:
        file_type = "Linear Chirp"

    # Assign label
    if match := pattern.search(file.name): # Walrus opperator! :=  Evaluates, assigns, and checks the logic, all in the same line
        file_time = match.group("date").split("_") # Splits year, month, day from hour, minute, second
        year, month,  day    = file_time[0].split("-")
        hour, minute, second = file_time[1].split("-")
        label = file_channel + " " + file_type + f" UTC {hour}:{minute}:{second}"
        title = file_channel + f" {month}, {day}, {year}"

    else:
        label = file_channel + " " + file_type
        title = "Signal"

    freqs = df[keys[0]].dropna()
    amps = df[keys[1]].dropna()
    peaks = df[keys[2]].dropna()
    legend = df[keys[3]].dropna()
    
    points_to_mark = np.array([[freqs[peak], amps[peak]] for peak in peaks])

    data.append({
         "x": freqs,
         "y": amps,
         "legend": legend,
         "points_to_mark": points_to_mark,
         "label": label,
         "title": title
                 })

# %% Plot some data
def plot_overlapping_data(data, x_label="Frequency", y_label="Amplitude",
                           title="Signal Plot", filename="linear_plot.png"):
    # Initialize Figure and Axes
    fig, ax = plt.subplots(figsize=(10, 6))
    
    for item in data:
        # Parse through data
        x = item["x"]
        y = item["y"]
        points_to_mark = item["points_to_mark"]
        legend = item["legend"]

        try: # Handle the signal labels if it exists
            label = item["label"]
        except:
            label = "Signal"

        ax.plot(x, y, linewidth=1.5, label=label)

        # Iterate through points
        # points_to_mark has expected shape of (N, 2) array
        for i in range(points_to_mark.shape[0]):
            px, py = points_to_mark[i, 0], points_to_mark[i, 1]
            lbl = legend[i] if legend is not None else None
            ax.scatter(px, py, label=lbl)
    
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)
    ax.set_title(title)
    ax.grid(True, linestyle='--', alpha=0.7)
    
    if legend is not None:
        ax.legend()
    
    # savefig belongs to the Figure, close belongs to the pyplot module
    fig.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close(fig) 
    print(f"Plot saved as {filename}")





# %%
