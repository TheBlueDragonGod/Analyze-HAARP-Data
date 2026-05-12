function Humstracted = AdaptiveHumstractorRealTime(data_input,fs_in)
format compact
warning off all
fs = fs_in;
data_input = data_input - mean(data_input);
DataLength = length(data_input)/fs;
StepSize = 1/60;
P = 3;
Q = 200;
data_tracking = resample(data_input,P,Q);
fs = fs*(P/Q);
EstimationWaveformLength = StepSize*fs;
numSteps = floor((DataLength-StepSize)/StepSize) + 1;
Humtrack1H = zeros(numSteps, 2);
Humtrack3H = zeros(numSteps, 2);
Humtrack5H = zeros(numSteps, 2);
Humtrack7H = zeros(numSteps, 2);
Humtrack9H = zeros(numSteps, 2);
loop_idx = 1;
for DataLocation = 0:StepSize:(DataLength-StepSize)
    data_step = data_tracking((1+DataLocation*fs):(DataLocation*fs+EstimationWaveformLength));
    data_step_1H = sum(transpose(exp(-1i*2*pi*1*60/fs*(0:(EstimationWaveformLength-1)))).*data_step);
    data_step_3H = sum(transpose(exp(-1i*2*pi*3*60/fs*(0:(EstimationWaveformLength-1)))).*data_step);
    data_step_5H = sum(transpose(exp(-1i*2*pi*5*60/fs*(0:(EstimationWaveformLength-1)))).*data_step);
    data_step_7H = sum(transpose(exp(-1i*2*pi*7*60/fs*(0:(EstimationWaveformLength-1)))).*data_step);
    data_step_9H = sum(transpose(exp(-1i*2*pi*9*60/fs*(0:(EstimationWaveformLength-1)))).*data_step);
    Humtrack1H(loop_idx,:) = [abs(data_step_1H), atan2(imag(data_step_1H), real(data_step_1H))];
    Humtrack3H(loop_idx,:) = [abs(data_step_3H), atan2(imag(data_step_3H), real(data_step_3H))];
    Humtrack5H(loop_idx,:) = [abs(data_step_5H), atan2(imag(data_step_5H), real(data_step_5H))];
    Humtrack7H(loop_idx,:) = [abs(data_step_7H), atan2(imag(data_step_7H), real(data_step_7H))];
    Humtrack9H(loop_idx,:) = [abs(data_step_9H), atan2(imag(data_step_9H), real(data_step_9H))];
    loop_idx = loop_idx + 1;
end
clear data_tracking;
Frequency1H = derivative(unwrap(2*Humtrack1H(:,2)')/4/pi)/StepSize+1*60;
Frequency3H = derivative(unwrap(2*Humtrack3H(:,2)')/4/pi)/StepSize+3*60;
Frequency5H = derivative(unwrap(2*Humtrack5H(:,2)')/4/pi)/StepSize+5*60;
Frequency7H = derivative(unwrap(2*Humtrack7H(:,2)')/4/pi)/StepSize+7*60;
Frequency9H = derivative(unwrap(2*Humtrack9H(:,2)')/4/pi)/StepSize+9*60;
Weight1H = 1/var(Frequency1H/1);
Weight3H = 1/var(Frequency3H/3);
Weight5H = 1/var(Frequency5H/5);
Weight7H = 1/var(Frequency7H/7);
Weight9H = 1/var(Frequency9H/9);
TotalWeights = Weight1H + Weight3H + Weight5H + Weight7H + Weight9H;
WeightedFrequency = (Weight1H*Frequency1H/1 + Weight3H*Frequency3H/3 + Weight5H*Frequency5H/5 + Weight7H*Frequency7H/7 + Weight9H*Frequency9H/9)/(TotalWeights);
AverageFrequency = mean(WeightedFrequency);
FrequencyJitter = std(WeightedFrequency);
EstimationHalfLife = 1/6;
EstimationSteepnessCoefficient = (1/2)^(StepSize/EstimationHalfLife);
EstimationGeometricSeriesSum = 1/(1-EstimationSteepnessCoefficient);
SmoothedFrequency = zeros(1,length(WeightedFrequency));
SmoothedFrequency(1) = AverageFrequency;
for ii = 2:length(WeightedFrequency)
    SmoothedFrequency(ii) = SmoothedFrequency(ii-1)*EstimationSteepnessCoefficient + WeightedFrequency(ii)/EstimationGeometricSeriesSum;
end
fs = fs_in;
Humstracted = zeros(round(fs*DataLength),1);
EpochHalfLife = 1/15;
EpochSteepnessCoefficient = (1/2)^(StepSize/EpochHalfLife);
EpochGeometricSeriesSum = 1/(1-EpochSteepnessCoefficient);
NumberOfEpochsNeeded = ceil(log(0.20)/log(EpochSteepnessCoefficient));
FrequencyMeasurementTimes = (StepSize/2):StepSize:(length(SmoothedFrequency)*StepSize);
CurrentIndex = 0;
CurrentFrequency = SmoothedFrequency(1);
EpochLength = fs/CurrentFrequency;
CurrentDataPiece = data_input((CurrentIndex+1):(CurrentIndex+EpochLength));
Humstracted(CurrentIndex+(1:EpochLength)) = CurrentDataPiece;
CurrentIndex = CurrentIndex + round(fs/CurrentFrequency);
CurrentFrequency = SmoothedFrequency(2);
KeepGoing = 1;
%blah=0;
while KeepGoing == 1
  %  blah=blah+1
%     if blah==1874
%         blah=1874;
%     end
    CurrentIndex = CurrentIndex + round(fs/CurrentFrequency);
    CurrentFrequency = interp1(FrequencyMeasurementTimes, SmoothedFrequency, CurrentIndex/fs);
    
    %midified by MAG and MoCo 
   % if CurrentIndex>FrequencyMeasurementTimes(end)
    %    CurrentFrequency =SmoothedFrequency(end);
    %else
    %        CurrentFrequency = interp1(FrequencyMeasurementTimes, SmoothedFrequency, CurrentIndex/fs);
    %end
    
     if isnan(CurrentFrequency)
         CurrentFrequency =SmoothedFrequency(end);
     end
    
    %%%
    EpochLength = fix(round(fs/CurrentFrequency));
    CurrentDataPiece = data_input((CurrentIndex+1):(CurrentIndex+EpochLength));
    if (CurrentIndex+1-NumberOfEpochsNeeded*EpochLength) >= 1
        ForwardEpoch = zeros(EpochLength,1);
        BackwardEpoch = zeros(EpochLength,1);
        EpochWeightSum = 0;
        for ii = 1:NumberOfEpochsNeeded
            ForwardEpoch = ForwardEpoch   + data_input((CurrentIndex+1+ii*EpochLength):(CurrentIndex+(ii+1)*EpochLength))*EpochSteepnessCoefficient^(ii-1);
            BackwardEpoch = BackwardEpoch + data_input((CurrentIndex+1-ii*EpochLength):(CurrentIndex-(ii-1)*EpochLength))*EpochSteepnessCoefficient^(ii-1);
            EpochWeightSum = EpochWeightSum + EpochSteepnessCoefficient^(ii-1);
        end
        WaveformToSubtract = 0.5*(ForwardEpoch + BackwardEpoch)/EpochWeightSum;
        Humstracted(CurrentIndex+(1:EpochLength)) = CurrentDataPiece - WaveformToSubtract;
    else
        Humstracted(CurrentIndex+(1:EpochLength)) = CurrentDataPiece;
    end

    if (CurrentIndex + (NumberOfEpochsNeeded+2)*EpochLength + 1) >= length(data_input)
        Humstracted((CurrentIndex+1):end) = data_input((CurrentIndex+1):end);
        KeepGoing = 0;
    end
end