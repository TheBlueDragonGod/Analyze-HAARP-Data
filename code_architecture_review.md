# HAARP Codebase — Architectural & Code Quality Review

## Executive Summary

This is a **research-grade scientific pipeline** built by someone who clearly understands the domain deeply. The DSP logic is sound, the intent is well-documented, and there is real architectural thinking happening (separation of concerns, a custom time-indexed array, a MATLAB singleton). However, the code reveals a very consistent pattern: **you get the hard engineering right, then struggle with the "glue" — the configuration, state management, and the messy details that connect components together.** The result is code that is harder to reuse and test than it needs to be.

---

## What You Are Doing Right ✅

### 1. Separation of Concerns (The Module Split is Good)
You have correctly identified that different *kinds* of work belong in different files:
- `fileHandler` → I/O only
- `DSP` → math only
- `scheduleHandler` → schedule logic only
- `plottingHandler` → visualization only
- `main` → orchestration only

This is the right instinct and it pays off. When you need to debug a bad FFT, you go to `DSP.py` and nowhere else. This structure is a strength.

### 2. `TimeArray` — A Genuinely Good Abstraction
Subclassing `np.ndarray` to allow datetime-based slicing is non-trivial and you pulled it off correctly. The `__array_finalize__` hook is properly implemented, and propagating `start_time` on slices is the right move. This makes the code in `main.py` read almost like prose (`data[startTime:stopTime]`). **This is the best piece of code in the repository.**

### 3. The MATLAB Engine Singleton (`matlab_bridge.py`)
Starting the MATLAB engine is extremely expensive (~10-30 seconds). Using the module-level `_engine` variable as a lazy singleton so it starts once and is reused is exactly the right pattern. Clean shutdown via `stopEngine()` is also correct.

### 4. The Goertzel Filter with Coefficient Caching
The `GoertzelFilter` class caches its coefficients and only recomputes them when the input parameters change. For a filter that gets called 60+ times per sub-schedule (once per pulse frequency), this is a meaningful performance optimization.

### 5. `fftSmart` — Correct DSP Hygiene
Using `rfft` for real data (2x faster, half the memory) and correctly compensating the one-sided spectrum by multiplying by 2 (excluding DC and Nyquist) is textbook-correct and shows real DSP knowledge.

### 6. MAD-Based Sferic Blanking
Using Median Absolute Deviation instead of standard deviation to detect sferics is the statistically correct choice — MAD is robust to the very outliers you are trying to detect, unlike std dev which would be skewed by them.

### 7. Comments and Self-Awareness
The code is genuinely funny and honest (`# Certified BRUH`, `# Fuck, I needed to :(`, `# WE LOVE MATLAB!!!!!!`). More importantly, the TODO comments are specific and actionable rather than vague. You know where the problems are. That is good.

---

## What You Are Doing Wrong / Struggling With ❌

### Problem 1: `constants.py` is a Mutable Global State Module — This is the #1 Architectural Problem

This is the single biggest structural flaw in the codebase.

```python
# In constants.py
DATAFILEPATH = Path(r"C:\Scripts\Analyze HAARP Data\November 2025\KT - SM4TS1 - 27188")
scheduleStartTime = datetime(2025, 11, 20, 3, 10, 00)
mainSchedule = []
```

```python
# In main.py — you then MUTATE the constants module at runtime
CONSTANT.DATAFILEPATH = data_file
CONSTANT.scheduleStartTime = time[0]
CONSTANT.scheduleStopTime = time[1]
main()
```

**Why this is a problem:**
- `constants.py` is not a constants file. It is a bag of global variables that get mutated. The name is a lie.
- Every module imports `constants as CONSTANT` and reads from it. This creates hidden, implicit dependencies between every module and this shared state. You cannot understand what `DSP.py` does without also knowing what `constants.py` currently contains.
- It makes the code untestable. You cannot run `main()` twice with different configurations in the same Python process without side effects leaking between runs.
- It makes the code non-reentrant. If you ever tried to parallelize the outer loop (running LF and KT at the same time), both would be writing to the same global variables and you'd get corrupted data.

**The fix:** Pass configuration as function arguments or a config dataclass.

```python
# Instead of mutating globals, create a config object
from dataclasses import dataclass

@dataclass
class RunConfig:
    data_path: Path
    start_time: datetime
    stop_time: datetime
    plot_dir: Path
    fs: float = 96000.0
    resample_freq: float = 20000.0

def main(config: RunConfig):
    data, t0, t1 = DataHandler.grabRelevantData(config.start_time, config.stop_time, config.data_path)
    ...
```

---

### Problem 2: The `@staticmethod` Decorator is Inconsistently Applied

This one trips you up repeatedly across multiple files.

In `dataHandler.py`:
```python
class DataHandler:
    def grabRelevantData(scheduleStartTime, scheduleStopTime, dataFilePath):  # ← Missing @staticmethod!
        ...
    
    @staticmethod  # ← This one has it
    def getAllRelatedFiles(...):
```

In `fileHandler.py`:
```python
    def getFileStartAndStop(file: Path) -> dict:  # ← Missing @staticmethod!
```
```python
    def loadH5(fileName):  # ← Missing @staticmethod!
```

In `scheduleHandler.py`:
```python
    def subScheduleStopTime(subSchedule, startTime):  # ← Missing @staticmethod!
```

In `DSP.py`:
```python
    def apply_zero_phase_lowpass_filter(data, cutoff, fs, order=4):  # ← Missing @staticmethod!
```

**Why this matters:** Python will interpret the first argument as `self` (the instance). If you ever call these methods on an *instance* instead of the class, you will get a cryptic `TypeError: takes X positional arguments but Y were given` error that is very hard to trace back to a missing decorator. It is also misleading to readers of the code.

**The fix:** Add `@staticmethod` to every method that does not use `self` or `cls`.

---

### Problem 3: You Are Calling `getFileStartAndStop` (Expensive!) Inside a Loop, Twice Per File

In `dataHandler.py`, inside `grabRelevantData`:
```python
for i in range(1, len(files), 2):
    ...
    filefs = fh.loadSpecificMatFileVariable(EWFile, "Fs")  # Opens file, reads 1 variable
    timeStamps = fh.getFileStartAndStop(EWFile)            # Opens file, reads Fs AGAIN, reads shape
```

And `getFileStartAndStop` itself calls:
```python
def getFileStartAndStop(file):
    fs = FileHandler.loadSpecificMatFileVariable(file, "Fs")     # Opens the .mat file
    numberOfSamples = FileHandler.getSizeOfVariable(file, "data")  # Opens the .mat file AGAIN
```

**For every single file pair, you are opening the same .mat file 3-4 times just to get metadata.** For 50+ file pairs, this is significant I/O overhead.

**The fix:** Load all metadata (Fs, data shape) in a single `scipy.io.loadmat` call using `variable_names=["Fs"]` and `scipy.io.whosmat()`, or better yet, cache file metadata so repeated calls are free.

---

### Problem 4: Dead Code is Everywhere and It Creates Confusion

`dataHandler.py` has approximately **35 lines of commented-out code** in `grabRelevantData` — the entire old cursor-based implementation. This is the "draft" version living alongside the "final" version. This is not documentation; it is noise that makes it hard to understand the current logic.

`fileHandler.py` has:
```python
# NSFiles = files[::2]
# EWFiles = files[1::2]
# files = []
# for i in range(len(NSFiles)):
#     ...
```
More commented-out code that was tried and abandoned.

`main.py` has commented-out `PlottingHandler` calls and entire alternate time configurations:
```python
# if CONSTANT.DEBUG: PlottingHandler.plotBasicSpectrogram(...)  # Why is this commented out?
# DATAFILEPATH = Path(r"A:\OneDrive\...")                       # Old path, still here
```

**The fix:** If the old code is truly dead, delete it. That is what Git is for — you can always get it back. If it is temporarily disabled, leave it; but make it clear *why* with a comment like `# TODO: Re-enable after debugging Issue #12`.

---

### Problem 5: The `if len(segment) == 0 or np.isnan(segment).any(): pass` — A Bug

In `dataHandler.py`:
```python
if len(segment) == 0 or np.isnan(segment).any():
    pass
```

This `pass` does absolutely nothing. The intent was clearly to *handle* this case (skip the segment, log a warning, something), but the code just... continues and tries to write the bad data anyway. This is a silent failure. You will get corrupted data in `allData` with no warning.

**The fix:**
```python
if len(segment) == 0 or np.isnan(segment).any():
    print(f"WARNING: Skipping segment from {readStartTime} to {readStopTime} — empty or contains NaN.")
    continue  # Actually skip it
```

---

### Problem 6: The `analyze_all_data` Flag is Confused About Its Own Purpose

```python
analyze_all_data = True  # Flag
if analyze_all_data:
    data_files = [...]
    times = [...]
    for data_file in data_files:
        for time in times:
            CONSTANT.DATAFILEPATH = data_file
            ...
            main()
else:
    main()  # ← This calls main() with whatever is hardcoded in constants.py
```

The comment in the code says *"I too have no idea but I am scared to get rid of it."* — the answer is that `else: main()` is a debugging shortcut that uses the hardcoded values in `constants.py`. It is dead code masquerading as a feature. The confusion exists *because* `constants.py` holds mutable state — if configuration was passed as arguments, the structure would be obvious.

---

### Problem 7: The `saveToH5` / `loadH5` Functions Have a Bug

In `fileHandler.py`:
```python
# saveToH5:
for attrName, attrValue in data_.items():   # ← Bug: iterates over top-level keys, not sub-dict keys
    if attrName != "Data":
        group.attrs[f"{name}_{attrName}"] = str(attrValue)

# loadH5:
for attrName, attrValue in group.attr.items():   # ← Bug: `.attr` should be `.attrs`
```

The `saveToH5` inner loop iterates over the wrong dictionary, so no attributes are ever actually saved. The `loadH5` function has a typo (`.attr` vs `.attrs`) that will throw an `AttributeError` on the first call. These functions have never been successfully tested end-to-end.

---

### Problem 8: The `digitallyRotate` Transformation Matrix is Incorrect

In `DSP.py`:
```python
# The comment says "NO IDEA WHAT this is. Gemini suggested it"
transformingMatrix = np.array([
    [np.cos(theta), -np.sin(theta)],
    [np.cos(theta),  np.cos(theta)]   # ← Bug: bottom row should be [sin(theta), cos(theta)]
])
```

A standard 2D rotation matrix is:
```
[[cos(θ), -sin(θ)],
 [sin(θ),  cos(θ)]]
```

The bottom-left element is `sin(θ)`, not `cos(θ)`. This means `phiData` (the polarization-rotated result) is derived from an incorrect projection. Whether this materially affects your results depends on the bearing angle, but at `θ=45°` for example, the error would be ~30%. This should be verified with a domain expert.

---

### Problem 9: `validFilePath` Checks in the Wrong Order

```python
@staticmethod
def validFilePath(filePath: Path) -> bool:
    if not filePath.is_file():   # ← Checked first — will throw on a non-existent path on some systems
        return False
    if not filePath.exists():    # ← Checked second — this should come FIRST
        return False
    return True
```

`filePath.is_file()` calls `os.stat()` internally. If the path does not exist at all, `.is_file()` returns `False` (it doesn't throw). So this *works*, but the logic reads backwards. More importantly, the `exists()` check is completely redundant — `is_file()` already implies `exists()`. The whole function reduces to `return filePath.is_file()`.

---

## Summary Table

| Area | Verdict | Priority |
|---|---|---|
| Module separation | ✅ Good | — |
| `TimeArray` abstraction | ✅ Excellent | — |
| MATLAB singleton | ✅ Good | — |
| Goertzel caching | ✅ Good | — |
| `fftSmart` / MAD blanking | ✅ Correct | — |
| Global mutable state (`constants.py`) | ❌ Major flaw | 🔴 High |
| Missing `@staticmethod` decorators | ❌ Inconsistent | 🟡 Medium |
| Repeated file I/O in loop | ❌ Performance bug | 🟡 Medium |
| `pass` on bad segment (silent failure) | ❌ Logic bug | 🔴 High |
| Dead commented-out code | ❌ Readability | 🟢 Low |
| `saveToH5` / `loadH5` broken | ❌ Bug | 🟡 Medium |
| Rotation matrix incorrect | ❌ Potential science bug | 🔴 High |
| `validFilePath` redundant check | ❌ Minor | 🟢 Low |

---

## The Core Pattern: Where You Consistently Get Stuck

You are very comfortable writing the *algorithm* and the *data transformation*. You struggle with **configuration and wiring** — how to pass data *between* things cleanly without resorting to shared global state. Every major problem above traces back to the same root cause: using `constants.py` as a global variable bag to avoid having to think about how configuration flows through the call stack. The fix is to make dependencies explicit: pass what a function needs as arguments, and return what it produces.

Once you solve that structural problem, the rest (dead code, missing decorators, the `pass` bug) become much easier to spot because the code's intent becomes clearer.
