"""
This function is where the magic happens. These functions actually do the cool 
Digital Signal Processing math. Among other things
"""

import pandas as pd
import matlab
import numpy as np
from scipy import signal
from scipy.signal import savgol_filter, butter, filtfilt, find_peaks
from scipy.interpolate import make_smoothing_spline
from pathlib import Path
from datetime import datetime, timedelta
import matlab_bridge as mb
from scipy import signal
import constants as CONSTANT
from pyproj import Geod

from scheduleHandler import ScheduleHandler as sh
from fileHandler import FileHandler as fh
from TimeArray import TimeArray

# Digital Signal Processing

class DSP():
    _g_filter = None # For tracking the Goertzel Filter
    
    # ---------------------------------------------------------------------------------------------------------------
    @staticmethod
    def normalize(data:np.ndarray) -> np.ndarray:
        return (data - data.min()) / (data.max() - data.min())
    # ---------------------------------------------------------------------------------------------------------------
    class GoertzelFilter:
        def __init__(self):
            # Persistent variables for efficiency
            self.lastN = None
            self.lastFreq = None
            self.lastFs = None
            self.lastBw = None
            self.coeffs = []
            self.omegas = []

        def getAmpAtFreq(self, data, targetFreq, fs, bandwidth=25):
            n = len(data)
            
            # Update coefficients only if parameters change
            if (n != self.lastN or targetFreq != self.lastFreq or 
                fs != self.lastFs or bandwidth != self.lastBw):
                
                # Calculate the range of bins to average (default is a 25Hz window)
                binResolution = fs / n
                numBins = max(1, int(round(bandwidth / binResolution)))
                centerK = targetFreq * n / fs
                
                # Create a range of k values centered on the target
                kValues = np.arange(centerK - numBins/2, centerK + numBins/2 + 1)
                self.omegas = 2 * np.pi * kValues / n
                self.coeffs = 2 * np.cos(self.omegas)
                
                self.lastN, self.lastFreq, self.lastFs, self.lastBw = n, targetFreq, fs, bandwidth

            amplitudes = []
            b = [1]
            
            # Iterate through the frequency "window" and average the results
            for coeff, omega in zip(self.coeffs, self.omegas):
                a = [1, -coeff, 1]
                s = signal.lfilter(b, a, data)
                sPrev = s[-1]
                sPrev2 = s[-2]

                realPart = sPrev - sPrev2 * np.cos(omega)
                imagPart = sPrev2 * np.sin(omega)
                amplitudes.append(np.abs(realPart + 1j * imagPart))
            
            return np.mean(amplitudes)
    # ---------------------------------------------------------------------------------------------------------------
    # A nice little wrapper so I can keep my file organized but  not have to write a massive line to call this.
    @staticmethod
    def amplitudeOfPulseAcrossData(data: np.array, f, fs, bandwidth=25) -> float:
        if DSP._g_filter is None:
            DSP._g_filter = DSP.GoertzelFilter()
            
        return DSP._g_filter.getAmpAtFreq(data, f, fs, bandwidth)
    # ---------------------------------------------------------------------------------------------------------------
    @staticmethod
    def amplitudeOfChirpAcrossData(data:np.ndarray, fStart, fStop, fs, filterCutOff = 25, filterOrder = 512):
        
        data = np.asarray(data).flatten()
        nPoints = len(data)
        
        # Generate perfect ramps
        t = np.arange(nPoints) / fs
        chirpRate = (fStop - fStart) / t[-1]
        
        phase = 2*np.pi * (fStart*t + 0.5*chirpRate*t**2)
        perfectChirpDown = np.exp(-1j*phase)
        perfectChirpUp = np.exp(1j*phase)
        
        # Deramp
        mixed = data * perfectChirpDown
        
        # Apply Low Pass
        b = signal.firwin(filterOrder+1, filterCutOff/(fs/2))
        
        # Zero Phase filtering
        mixed = signal.filtfilt(b, [1.0], mixed)
        
        # Ramp back up
        mixed = mixed * perfectChirpUp
        
        return DSP.fftSmart(mixed, fs)
    # ---------------------------------------------------------------------------------------------------------------
    @staticmethod
    def fftSmart(data, fs):
        # High-performance FFT that handles Real and Complex data appropriately.
        
        n = len(data)
        isComplex = np.iscomplexobj(data)

        if isComplex:
            amps = np.abs(np.fft.fft(data)) / n
            freqs = np.fft.fftfreq(n, 1/fs)
            
            # Shift to center 0 Hz
            amps = np.fft.fftshift(amps)
            freqs = np.fft.fftshift(freqs)
            positive_indices = freqs >= 0
            freqs = freqs[positive_indices]
            amps = amps[positive_indices]
        else:
            # rfft is 2x faster and uses 1/2 the memory
            # Downside, data must be real
            amps = np.abs(np.fft.rfft(data)) / n
            freqs = np.fft.rfftfreq(n, 1/fs)
            
            # Multiply by 2 to account for the discarded negative frequencies
            # (Exclude DC and Nyquist components as they aren't split)
            amps[1:-1] *= 2

        return freqs, amps
    # ---------------------------------------------------------------------------------------------------------------
    @staticmethod
    def resample(data, originalFs, targetFs):
        numSamples = data.shape[0]
        length = numSamples / originalFs
        return signal.resample(data, int(np.round(length*targetFs)))
    # ---------------------------------------------------------------------------------------------------------------
    @staticmethod
    def extractHum(data:np.ndarray, fs:float):
        eng = mb.getEngine()
        eng.addpath(str(CONSTANT.HUMSTRACTORFILEPATH.parent), nargout = 0)
        # Gotta reshape the data array into a column vector for matlab to use.
        data = eng.AdaptiveHumstractorRealTime(matlab.double(data.reshape(-1, 1).tolist()), float(fs))
        # This one is confusing. This is to convert from Matlab array to numpy array. 
        # Gotta reorder since MATLAB is column major order and numpy is row major order.
        data = np.array(data._data).reshape(data.size, order = "F")
        # Flatten so it is not a 2D array.
        data = np.asarray(data).flatten()
        return data
    # ---------------------------------------------------------------------------------------------------------------
    @staticmethod
    def digitallyRotate(nsData, ewData, rxLat, rxLon, txLat, txLon):
        # Takes datat that is oriented along NS and EW and rotates it
        # based on a receiver (rx) and transmitter (tx). This is so
        # all of the data gets put into one variable
        # NO IDEA WHAT this is. Gemini suggested it
        geod = Geod(ellps="WGS84")
        bearingAngleDeg, _, _ = geod.inv(rxLon, rxLat, txLon, txLat)
        
        # Convert bearing to radians for numpy trig functions
        theta = np.deg2rad(bearingAngleDeg)
        
        # Ensure inputs are handled as flat arrays for matrix multiplication
        dataMatrix = np.vstack([np.asarray(nsData).flatten(), np.asarray(ewData).flatten()])
        
        transformingMatrix = np.array([
            [np.cos(theta), -np.sin(theta)],
            [np.cos(theta),  np.cos(theta)]
        ])
        
        # Perform Rotation
        corrected = np.matmul(transformingMatrix, dataMatrix)
        
        phiData = corrected[0, :]
        # rData = corrected[1, :]
        
        return phiData
    # ---------------------------------------------------------------------------------------------------------------
    @staticmethod
    def blankSferics(data, threshold = 5):
        med = np.median(data)
        mad = np.median(np.abs(data - med))
        # MAD: Median Absolute Deviation
        
        # Cap the data at +/- the MAD threshold
        upper_limit = med + (threshold * mad)
        lower_limit = med - (threshold * mad)
        
        return np.clip(data, lower_limit, upper_limit)
    # ---------------------------------------------------------------------------------------------------------------
    @staticmethod
    def peakDetect(data, samplesBetweenPeaks=0.01):
        # Detects peaks in the data that are above a certain threshold and separated by a minimum distance.
        # Calculate a robust threshold based on the median absolute deviation
        medianVal = np.median(np.abs(data))
        mad = np.median(np.abs(data - medianVal))
        
        # Use scipy's find_peaks with the calculated threshold and minimum distance
        peaks, _ = signal.find_peaks(np.abs(data), distance=samplesBetweenPeaks)
        
        return peaks
    # ---------------------------------------------------------------------------------------------------------------
    # ---------------------------------------------------------------------------------------------------------------
    def apply_zero_phase_lowpass_filter(data, cutoff, fs, order=4):
        nyquist = 0.5 * fs
        normal_cutoff = cutoff / nyquist
        b, a = butter(order, normal_cutoff, btype='low', analog=False)
        # filtfilt processes forward and backward, cancelling out all time delay
        # Important for not skewing my frequency data
        return filtfilt(b, a, data)
    # ---------------------------------------------------------------------------------------------------------------

    # ---------------------------------------------------------------------------------------------------------------