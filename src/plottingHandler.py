"""
This is where plotting functions go. Not much to say beyond they shouldn't do any math or processing.
"""
import numpy as np
from scipy import signal
from scipy import signal
import constants as CONSTANT
import matplotlib.pyplot as plt
import matplotlib
from matlab_bridge import getEngine

matplotlib.use('Agg') # Uninteractive backend

class PlottingHandler:
    @staticmethod
    def plot_basic_spectrogram(data, fs, custom_title="Spectrogram of Input Data", directory = CONSTANT.PLOTDIRECTORY):
        """
        Creates and plots a spectrogram for the given input data.
        """
        print(f"Plotting {custom_title}")
        # Spectrogram Parameters
        windowLength = 256
        overlapLength = int(np.round(windowLength * 0.5))
        nfft = windowLength

        # Generate Spectrogram
        # nperseg is window length, noverlap is overlap length
        f, t, Sxx = signal.spectrogram(
            data, 
            fs=fs, 
            window='hann', 
            nperseg=windowLength, 
            noverlap=overlapLength, 
            nfft=nfft,
            detrend=False,
            return_onesided=not np.iscomplexobj(data)
        )

        # Display Plot
        plt.figure(figsize=(10, 6))
        # use pcolormesh for the heatmap; shading='gouraud' approximates MATLAB's look
        plt.pcolormesh(t, f, 10 * np.log10(Sxx + 1e-20), shading='gouraud', cmap='viridis')
        
        plt.title(custom_title)
        plt.ylabel('Frequency [Hz]')
        plt.xlabel('Time [sec]')
        plt.colorbar(label='Intensity [dB]')
        plt.tight_layout()
        
        plt.savefig(str(directory / (f"{custom_title}.png")), dpi=300)
        plt.close()

    @staticmethod
    def plot_basic_interactable_spectrogram(data, fs, custom_title="Interactable Spectrogram of Input Data", directory = CONSTANT.PLOTDIRECTORY):
        """
        Creates and saves a MATLAB spectrogram for the given input data.
        This is advantages as these spectrograms can be analyzed later.
        """
        print(f"Saving Interactable Spectrogram {custom_title}")

        # Spectrogram Parameters
        windowLength = 256
        overlapLength = int(np.round(windowLength * 0.5))
        nfft = windowLength
        eng = getEngine()

        eng.spectrogram(
                        data, 
                        eng.hann(float(windowLength)), # window: MATLAB needs the actual vector
                        float(overlapLength),          # noverlap
                        float(nfft),                   # nfft
                        float(fs),                     # fs
                        'yaxis',                       # To ensure the plot orientation matches SciPy
                        nargout=0                      # Tells MATLAB to plot instead of returning data
                    )

        eng.title(f"{custom_title}")
        eng.saveas(eng.gcf(), str(directory / (f"{custom_title}.fig")), nargout=0)

        eng.close(eng.gcf())
        
    @staticmethod
    def plot_line(x, y, x_label="Time", y_label="Amplitude", title="Signal Plot", filename="linear_plot.png"):
        """
        Plots a simple linear line and save}s it to disk.
        """
        plt.figure(figsize=(10, 6))
        
        # Create the plot
        plt.plot(x, y, color='blue', linewidth=1.5, label='Signal')
        
        # Custom Labels and Title
        plt.xlabel(x_label)
        plt.ylabel(y_label)
        plt.title(title)
        
        # Add a grid - helpful for checking pulse alignment
        plt.grid(True, linestyle='--', alpha=0.7)
        
        # Save the figure
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close() # Close to free up memory during large analysis loops
        print(f"Plot saved as {filename}")

    @staticmethod
    def plot_line_with_marked_points(x, y, points_to_mark, legend=None, x_label="Time", 
                                y_label="Amplitude", title="Signal Plot", filename="linear_plot.png"):
        # Initialize Figure and Axes
        fig, ax = plt.subplots(figsize=(10, 6))
        
        ax.plot(x, y, color='blue', linewidth=1.5, label='Signal')

        # Iterate through points
        # points_to_mark has expected shape of (N, 2) array
        for i in range(points_to_mark.shape[0]):
            px, py = points_to_mark[i, 0], points_to_mark[i, 1]
            lbl = legend[i] if legend is not None else None
            ax.scatter(px, py, label=lbl, c='r')
        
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

    