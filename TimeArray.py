import numpy as np
from datetime import datetime

class TimeArray(np.ndarray):
    def __new__(cls, input_array, start_time, fs):
        obj = np.asanyarray(input_array).view(cls)
        # Ensure start_time is stored as numpy datetime64 for fast math
        obj.start_time = np.datetime64(start_time)
        obj.fs = fs
        return obj

    def __array_finalize__(self, obj):
        if obj is None: return
        self.start_time = getattr(obj, 'start_time', None)
        self.fs = getattr(obj, 'fs', None)

    def _to_numpy_dt(self, t):
        """Converts datetime.datetime or strings to np.datetime64."""
        if t is None: return None
        if isinstance(t, datetime):
            return np.datetime64(t)
        if isinstance(t, str):
            return np.datetime64(t)
        return t

    def _time_to_idx(self, time_val):
        t = self._to_numpy_dt(time_val)
        if t is None: return None
        
        # O(1) Algebra: Calculate offset in seconds
        delta = (t - self.start_time) / np.timedelta64(1, 's')
        idx = int(round(delta * self.fs))
        return max(0, min(idx, self.size))

    def __getitem__(self, key):
        # Check if the slice uses datetimes, strings, or np.datetime64
        if isinstance(key, slice):
            start_idx = self._time_to_idx(key.start)
            stop_idx = self._time_to_idx(key.stop)
            
            # If at least one part of the slice was a time object
            if start_idx is not None or stop_idx is not None:
                new_slice = slice(start_idx, stop_idx, key.step)
                result = super().__getitem__(new_slice)
                
                # Update the start_time of the new slice so it is accurate
                if hasattr(result, 'start_time') and start_idx is not None:
                    offset_ns = int((start_idx / self.fs) * 1e9)
                    result.start_time += np.timedelta64(offset_ns, 'ns')
                return result

        # Handle single time lookup
        if isinstance(key, (datetime, str, np.datetime64)):
            return super().__getitem__(self._time_to_idx(key))

        return super().__getitem__(key)

if __name__ == "__main__":
    # --- Verification ---
    from datetime import datetime, timedelta

    # 10 seconds of data at 100Hz
    raw = np.linspace(0, 10, 1000)
    t_start = datetime(2026, 2, 24, 12, 0, 0)
    data = TimeArray(raw, t_start, fs=100)

    # Create standard datetime objects for indexing
    t1 = t_start + timedelta(seconds=2)
    t2 = t_start + timedelta(seconds=5)

    # Indexing with datetime objects!
    subset = data[t1 : t2]

    print(f"Original Start: {data.start_time}")
    print(f"Slice Start:    {subset.start_time}")
    print(f"Slice Length:   {len(subset)} points") # Should be 300