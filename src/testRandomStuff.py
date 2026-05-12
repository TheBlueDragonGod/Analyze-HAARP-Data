import matlab.engine

print("Starting MATLAB engine...")
eng = matlab.engine.start_matlab()

# Run a simple MATLAB command through Python
result = eng.sqrt(144.0)

print(f"The bridge is working! MATLAB says the square root of 144 is: {result}")

eng.quit()