# Features to Add

## GUI Architecture Summary

## Overview
A lightweight, controller-only desktop GUI designed to act as a frontend for a Python-based HAARP VLF data processing pipeline. The GUI handles user inputs and configuration but offloads all heavy processing and plotting to the backend script. Generated plots are saved directly to a folder, not rendered in the UI.

## Recommended Framework
**CustomTkinter** (or standard PyQt/Tkinter)
* **Why:** Perfect for building simple, modern-looking, "remote control" style desktop applications. Since the GUI doesn't need to embed or render complex matplotlib/PyQtGraph spectrograms, a lightweight framework is the most efficient choice.

## Core GUI Components & Layout

### 1. Data Configuration
* **Data Directory Picker:** A "Browse" button allowing the user to select the root folder containing the raw data.
* **WALDO Format Support:** The backend will specifically target and process `.mat` files structured in the WALDO format (as defined by waldo.world).

### 2. Analysis Parameters
* **Schedule Uploader:** A file picker strictly limited to uploading `.txt` files (e.g., `HAARP SCEDULE PLAN.txt`).
* **Time Range Inputs:** Text fields or datetime spinners to specify the exact start and end times for the analysis window.
* **Dynamic Antenna Selector:** A dropdown menu that automatically populates its options by scanning the selected Data Directory for valid antenna files.

### 3. Execution & Monitoring
* **Run Button:** Triggers the backend Python processing pipeline (Format -> PreProcess -> Process -> Plot/Save).
* **Status / Progress Bar:** A visual indicator combined with a simple text readout (e.g., "Extracting Humstractor noise...", "Saving spectrograms...") to keep the user informed of the script's progress, as processing massive arrays takes time.

## Workflow
1. User selects the data directory.
2. The GUI scans the directory and populates the Antenna dropdown.
3. User selects the desired Antenna, specifies the Time Range, and uploads the `.txt` Schedule.
4. User clicks "Run".
5. The progress bar updates as the Python backend processes the WALDO `.mat` files.
6. Final plots (resonances, density, heights) are saved to an output folder.