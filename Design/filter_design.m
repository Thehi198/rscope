close all;
fc = 10e6;                 % cutoff
fs = 125e6;                % ADC sample rate (set to yours)
N_bits = 8;
C  = 100e-12;
Q  = [0.541196100 1.306562964];
K  = 3 - 1 ./ Q;
R  = 1/(2*pi*fc*C);
w0 = 2*pi*fc;

components = struct( ...
    'R1_ohm', R*ones(1,2), 'R2_ohm', R*ones(1,2), ...
    'C1_F', C*ones(1,2),   'C2_F', C*ones(1,2), ...
    'opAmpGain', K, 'qualityFactor', Q, ...
    'cutoffFrequency_Hz', fc*ones(1,2));

H = tf(1,1);
for n = 1:2
    H = H * tf(K(n)*w0^2, [1 w0/Q(n) w0^2]);
end

f = logspace(log10(fc/100), log10(max(fc*100, fs)), 1000);
mag_dB   = 20*log10(squeeze(bode(H, 2*pi*f)));
atten_dB = mag_dB - max(mag_dB);
mag_bits = N_bits + atten_dB/(20*log10(2));   % 0 = full-scale tone reduced to 1 LSB

figure;
yyaxis left
semilogx(f, mag_dB, 'LineWidth', 1.2); ylabel('Magnitude (dB)');
yyaxis right
semilogx(f, mag_bits, '--', 'LineWidth', 1.2); ylabel('Equivalent ADC bits');
yline(N_bits, ':', sprintf('%d-bit full scale', N_bits), 'LabelHorizontalAlignment', 'left');
yline(0,  ':', '1 LSB',   'LabelHorizontalAlignment', 'left');
yline(-1, ':', '1/2 LSB', 'LabelHorizontalAlignment', 'left');
xline(fc,   '--', 'f_c',     'LabelVerticalAlignment', 'middle');
xline(fs/2, '--', 'Nyquist', 'LabelVerticalAlignment', 'middle');
xlabel('Frequency (Hz)'); grid on;
title(sprintf('4th-Order Butterworth Sallen-Key, f_c = %.3g Hz', fc));

fprintf('Attenuation at Nyquist: %.1f dB (need %.1f dB for 1/2 LSB)\n', ...
    -interp1(f, atten_dB, fs/2), 20*log10(2^(N_bits+1)));