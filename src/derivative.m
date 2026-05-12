function Out = derivative(In)

Difference = diff(In);
Out = 0.5 * ([0 Difference] + [Difference 0]); 
