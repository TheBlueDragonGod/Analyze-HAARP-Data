""" 
Not very well organized but it's a place to store a bunch of random "constants"
This is more a location to put constants and global like variables.
"""

from pathlib import Path
import math as m
import numpy as np
from datetime import datetime, timedelta

# Define Constants
DEBUG = False # Toggle for creating intermittent plots

SMOOTH_CURVES = True

# File Constants
# One Drive Data Path
# DATAFILEPATH = Path(r"A:\OneDrive - The University of Colorado Denver\Work\RA Position Stuff\HAARP Analysis\2025 PAARS Analysis\Data\All Data")

# DATAFILEPATH = Path(r"C:\Scripts\Analyze HAARP Data\November 2025\LF - SM4TS2 - 26456")
# DATAFILEPATH = Path(r"C:\Scripts\Analyze HAARP Data\November 2025\KT - SM4TS1 - 27188")
DATAFILEPATH = Path(r"C:\Scripts\Analyze HAARP Data\November 2025\CV - UFL Copper Center")

WORKINGDIRECTORY = Path.cwd()

EXAMPLEFILEPATH = Path(r"C:\OneDrive - The University of Colorado Denver\Work\RA Position Stuff\HAARP Analysis\2025 PAARS Analysis\Data\All Data\AK250813014500_001.mat")

PROCESSEDFILES = WORKINGDIRECTORY / Path("ProcessedData")

HUMSTRACTORFILENAME = Path("AdaptiveHumstractorRealTime.m")

HUMSTRACTORFILEPATH = WORKINGDIRECTORY / Path("src") / HUMSTRACTORFILENAME

PLOTDIRECTORY = Path(r"C:\Scripts\Analyze HAARP Data\PLOTS")


HAARPLat = 62.39
HAARPLon = -145.15

fs = 96000.0
resampleFrequency = 20000.0

# Day Time
scheduleStartTime = datetime(2025, 11, 20, 3, 10, 00)
scheduleStopTime = datetime(2025, 11, 20, 3, 14, 30)

# # Evening Time
# scheduleStartTime = datetime(2025, 11, 20, 6, 5, 00)
# scheduleStopTime = datetime(2025, 11, 20, 6, 9, 30)

# This will be utalized to store the main schedule
mainSchedule = []

# General Engineering Constants
# Permittivity of free space (F/m)
eps0 = 8.8541878128e-12

# Permeability of free space (H/m)
mu0 = 4*m.pi*1e-7

# Intrinsic impedance of free space (Ohms)
eta0 = m.sqrt(mu0/eps0)

# Speed of light in vacuum (m/s)
c = 1/m.sqrt(mu0*eps0)

# Elementary charge (C)
e = 1.602176634e-19

# Electron mass (kg)
me = 9.1093837015e-31

# Proton mass (kg)
mp = 1.67262192369e-27

# Neutron mass (kg)
mn = 1.67492749804e-27

# Boltzmann constant (J/K)
kB = 1.380649e-23

# Avogadro number (/mole)
N = 6.02214076e23

# Planck constant (J/Hz)
h = 6.62607015e-34

# Gravitational acceleration (m/s^2)
g = 9.80665

# Universal constant of gravity (Nm^2/kg^2)
G = 6.67430e-11

# Electron-volt (J)
eV = 1.602176634e-19