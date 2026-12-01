"""Add the commercial current amplifiers to the note: Section 2.7 (the instruments), Section 6.11 (the leading
designs against them, with Figure 34), Tables A2.6, A6.40, A6.41 and D.5, item 25 of Appendix C, the rows of
Appendix E, and one sentence each in the opening, the openings of Chapters 2 and 6 and Section 9.4.

Usage: python add_commercial_benchmark.py NOTE EXPECTED_HASH [--dry-run]

EXPECTED_HASH is the first 12 hex digits of the note's SHA-256; the note is written only if it still has that hash
and every anchor below occurs exactly once.  Run renumber_figures_from_34.py first, so that the new Figure 34 is not
shifted.  The numbers come from benchmark_commercial.py (its printout and --tables); the instruments are described
by class, transimpedance and bandwidth.
"""
import hashlib
import sys
from pathlib import Path

S27 = r"""### 2.7 Commercial current amplifiers

Instead of a TIA built for it, a receiver can use a packaged current amplifier. Such an instrument takes the photocurrent at a coaxial input and delivers a voltage at a 50-Ω output, with a transimpedance fixed at the factory or switched in decades. It needs no layout, no stability analysis and no servo design of its own, and its datasheet states what it does. A design is therefore worth building only where it does better than such an instrument, and this note uses two families of them as a second benchmark. Each instrument is identified here by its class, transimpedance and bandwidth; Table A2.6 lists the values used and the source capacitance at which they hold, and Table D.5 the datasheets.

**A fixed-gain family.** Its three members have 5, 20 and 50 kV/A into 50 Ω, with 400, 200 and 100 MHz of bandwidth at 2–4 pF of source capacitance (2–10 pF for the slowest; p1 of each datasheet). The 50-kV/A member misses the 150-MHz band and is not compared. The input is a virtual 50–56 Ω at DC. Its range for linear amplification is ±200 µA at 5 kV/A and ±60 µA at 20 kV/A, the input currents that drive the outputs to their linear ±1.0 V and ±1.2 V into 50 Ω, and each datasheet shows a 100-MHz tone within that range: 200 µA peak to peak gives 1.02 V peak to peak, and 50 µA gives 1.03 V (p4). A trimmer adds a current of up to ±200 µA or ±100 µA at the input to cancel a static input current, such as the amplifier's own bias current of 2–12 µA.

**A 200-MHz variable-gain commercial amplifier.** Its transimpedance is switched from $10^2$ to $10^8$ V/A into 50 Ω in decade steps, in two modes. In the low-noise mode the feedback resistor of the first stage sets the gain; in the high-speed mode that stage has the resistor of the next lower gain, and a gain of 10 follows it (block diagram, p1). Only two settings reach 150 MHz: $10^2$ V/A in the low-noise mode, with 200 MHz, and $10^3$ V/A in the high-speed mode, with 175 MHz; every other setting has 80 MHz or less (p2). Its output swings ±1 V into 50 Ω for linear amplification, so its maximum input current is ±10 mA at $10^2$ V/A and ±1 mA at $10^3$ V/A, and its slew rate of 1000 V/µs carries that swing up to $1000\ \mathrm{V/\mu s}/(2\pi\times1\ \mathrm{V})$ = 159 MHz (p2, p5). Its input is DC-coupled at every setting, because the AC coupling it offers follows the first stage (p1), so a DC current at its input takes part of the ±10 mA.

What the datasheets give, in the terms of this note, is the following.
- **Transimpedance and ceiling.** Both are specified into 50 Ω. The ceiling of Eq. (49) follows from the input range alone, $I_{\max} = I_{\mathrm{pk}}/\sqrt2$ rms, with $I_{\mathrm{pk}}$ the range for linear amplification.
- **Noise.** The densities are the output noise divided by the DC transimpedance, measured with the input open but shielded, so they include the amplifier's own input capacitance but not a photodiode's. The fixed-gain datasheets print the spectrum up to 800 and 400 MHz with two markers (p3). That of the 5-kV/A member is flat within the reading of the plot up to 150 MHz, at 20.6 pA/√Hz at 100 MHz, and rises to 44 pA/√Hz at 580 MHz. That of the 20-kV/A member rises steadily from 4.8 pA/√Hz at 10 MHz to 10.4 pA/√Hz at 200 MHz. The variable-gain datasheet gives one density per setting, 180 pA/√Hz at $10^2$ V/A and 155 pA/√Hz at $10^3$ V/A, both measured at 1 MHz, and an integrated figure measured over three times the bandwidth (p2).
- **DC.** In the balanced pair the servo of Section 8.9 can still hold the imbalance at zero, through a resistor at the input connector. Without it, a static imbalance takes part of the input range: the fixed-gain trimmers cancel up to ±200 µA or ±100 µA of it, and the variable-gain amplifier at $10^2$ V/A carries it within its ±10 mA.
- **Source capacitance and bias.** The bandwidths are specified from 2–4 pF of source capacitance including the cable, which adds about 1 pF per centimetre (fixed-gain datasheets, p1). The pair's 1 pF lies below that, so the specified bandwidths hold if the photodiodes sit at the input connector. Each instrument provides one adjustable detector bias, so the pair's second bias needs its own supply.

Section 6.11 sets the leading designs against the four settings that reach 150 MHz, on the definitions of Section 2.1.
"""

S611 = r"""### 6.11 How the designs compare with commercial current amplifiers

Section 6.8 set the leading designs against a front end assembled from a termination and an RF amplifier. The commercial current amplifiers of Section 2.7 are the finished alternative, and this section sets the same designs against them on the same definitions: a 150-MHz noise band, a 100-MHz tone, and the imbalance servoed to zero. Four settings reach the band: the fixed-gain amplifiers with 5 kV/A at 400 MHz and with 20 kV/A at 200 MHz, and the variable-gain amplifier at $10^2$ V/A in its low-noise mode (200 MHz) and at $10^3$ V/A in its high-speed mode (175 MHz). Tables A6.40 and A6.41 give the numbers and Figure 34 draws them; `scripts_archive/benchmark_commercial.py` computes them from the datasheet values in `data/commercial_current_amplifiers.json`.

**Their noise in the band.** Each fixed-gain datasheet prints its spectrum with two markers (p3), and we fit it with a white part and a part that grows as $f^2$, the form of Eq. (19):

$$
S_{\mathrm{open}}(f) = s_0 + s_2 f^2,
\qquad
s_2 = \frac{i_2^2 - i_1^2}{f_2^2 - f_1^2},
\qquad
s_0 = i_1^2 - s_2 f_1^2,
$$

where $i_1$ and $i_2$ are the input-referred densities at the marker frequencies $f_1$ and $f_2$. For the 5-kV/A amplifier the markers read 102.95 and 219.73 nV/√Hz at the output, that is $i_1$ = 20.59 pA/√Hz at 100 MHz and $i_2$ = 43.95 pA/√Hz at 580 MHz. Then $s_2$ = (43.95² − 20.59²)/(580² − 100²) pA²/(Hz·MHz²) = $4.62\times10^{-3}$ pA²/(Hz·MHz²) and $s_0$ = 20.59² − $4.62\times10^{-3}$ × 100² = 377.7 pA²/Hz, so the white part is 19.4 pA/√Hz and the density at 150 MHz 21.9 pA/√Hz, within the reading of the plotted spectrum. Over the band $B$ = 150 MHz the fit integrates to $\sqrt{s_0B + s_2B^3/3}$ = 248.7 nA rms. For the 20-kV/A amplifier, 4.83 pA/√Hz at 10 MHz and 10.40 pA/√Hz at 200 MHz give a white part of 4.81 pA/√Hz, 8.42 pA/√Hz at 150 MHz and 76.5 nA rms. The datasheets also give an integrated noise, 4 and 1.0 µA peak to peak, which is 0.667 and 0.167 µA rms with the factor of six between peak to peak and rms that the variable-gain datasheet states (p2). The fits reach these values when integrated up to 539 and 308 MHz, 1.35 and 1.54 times the bandwidths, about the noise bandwidth of a response that rolls off there. We take the variable-gain amplifier's densities as white, as Section 6.7 did for the single-chip TIAs: 180 pA/√Hz × $\sqrt{150\ \mathrm{MHz}}$ = 2.205 µA rms at $10^2$ V/A and 1.898 µA rms at $10^3$ V/A. Its integrated figures, 2.5 and 1.9 µA rms over three times the bandwidth through a first-order filter (p2), correspond to 163–174 and 132–141 pA/√Hz of white noise, depending on whether its own response is a single pole or of second order, so the spot values may overstate its band noise by 0.3–0.9 dB and 0.8–1.4 dB.

The pair's 1 pF adds a current $e_n\,2\pi fC_D$ at the input, with $e_n$ the input voltage noise of each datasheet, 3.5, 0.9 and 2.8 nV/√Hz. Added in power, as we do, it raises the band noise by at most 0.5 %, to 249.8 and 76.8 nA rms for the fixed-gain amplifiers. Added in amplitude, which applies if the measured density is that same voltage noise acting on the input's own capacitance, it would raise it by 0.6–0.7 dB for the fixed-gain amplifiers and by 0.1 dB for the variable-gain amplifier. The comparison uses the smaller value, which favours the instruments. The designs have 36.5–136.5 nA rms in the dark (Table A6.35).

**Small signal (Figure 34(a)).** For the same small tone, a design's advantage over an instrument is $A_c = 20\log_{10}(i_{n,B,c}/i_{n,B})$, the ratio of their band noises with the shot noise of the pair in both, as in Section 6.8 (Table A6.41).
- **The 5-kV/A amplifier is, in noise, the 50-Ω chain of Section 2.1.** Its band average, 249.8 nA / $\sqrt{150\ \mathrm{MHz}}$ = 20.4 pA/√Hz, is that of a termination followed by an amplifier of 1.0 dB noise figure (Eq. (1)). Every design is quieter: OPA855 by 14.0 dB in the dark, 9.7 dB at 0.1 mA, 3.4 dB at 1 mA and 0.5 dB at 10 mA, 0.1–1.0 dB less than its lead over the chain with a 2-dB amplifier.
- **The 20-kV/A amplifier is a quiet TIA.** Its band average, 6.27 pA/√Hz, is about a third of the Johnson noise of 50 Ω, which only an input whose low impedance comes from feedback can achieve. It lies among the designs: OPA955, OPA855 and the pHEMT composite are 3.8–6.5 dB quieter in the dark, while OPA818 and the high-voltage composite are 0.9 and 5.0 dB noisier. From 1 mA up the shot noise brings them all within 0.9 dB of it. For OPA855 at 1 mA, for example, the instrument has $\sqrt{76.8^2 + 219.2^2}$ = 232.3 nA rms against the design's 224.8 nA, so $A_c = 20\log_{10}(232.3/224.8)$ = 0.3 dB.
- **The variable-gain amplifier is far noisier.** At $10^2$ V/A every design leads it by 24.2–35.6 dB in the dark, 18.7–20.0 dB at 1 mA and 7.7–7.8 dB at 20 mA. Its 180 pA/√Hz is the noise of a 50-Ω chain whose amplifier has a noise figure of 19.9 dB.

**Ceiling.** The fixed-gain amplifiers' ceilings are $200\ \mathrm{\mu A}/\sqrt2$ = 141.4 µA rms at 5 kV/A and $60\ \mathrm{\mu A}/\sqrt2$ = 42.4 µA rms at 20 kV/A, 3.8 and 12.8 times below OPA855's 0.541 mA rms, and fully modulated light reaches them at only 0.20 and 0.06 mA. The variable-gain amplifier carries 7.07 mA rms at $10^2$ V/A, 13 times OPA855's ceiling and 2.2 times the high-voltage composite's 3.18 mA, but only 0.71 mA at $10^3$ V/A. In the terms of Section 2.1 and Eq. (5), the 5-kV/A amplifier is a 50-Ω chain whose amplifier has a 1.0-dB noise figure and compresses at −36.0 dBm, and the variable-gain amplifier at $10^2$ V/A one with a 19.9-dB noise figure that compresses at −2.0 dBm (Table A6.40).

**Dynamic range (Figure 34(b)).** With these noises and ceilings, Eqs. (50) and (28) give the electronic and usable dynamic ranges of Table A6.40.
- **The fixed-gain amplifiers trail every design from 0.1 mA up.** At 1 mA their usable dynamic range is 52.6 dB (5 kV/A) and 45.2 dB (20 kV/A), against 67.6–69.6 dB for the designs, and at 10 mA 45.7 and 35.7 dB against 57.8–73.1 dB. For the 20-kV/A amplifier at 1 mA the tone is held to its ceiling, and $20\log_{10}(42.43\ \mathrm{\mu A}/232.3\ \mathrm{nA})$ = 45.2 dB. Only below 64 and 90 µA, where the light limits every tone and the noise alone decides, is the 20-kV/A amplifier ahead of OPA818 and of the high-voltage composite.
- **The variable-gain amplifier at $10^2$ V/A overtakes the single op amps at a few milliamperes.** Its own noise outweighs the shot noise, so its electronic dynamic range hardly changes with the photocurrent: 70.1 dB from the dark to 1 mA and 69.3 dB at 20 mA. Its usable dynamic range is 30.1, 50.1, 69.7 and 69.3 dB at 0.1, 1, 10 and 20 mA. At 10 mA, for example, $20\log_{10}\big(7.071\ \mathrm{mA}/\sqrt{2204.6^2 + 693.3^2}\ \mathrm{nA}\big)$ = 69.7 dB, 11.9 dB above OPA855 and 8.5 dB above OPA818. It overtakes OPA855, OPA955 and the pHEMT composite at 3.94–4.18 mA and OPA818 at 5.12 mA, but the high-voltage composite only at 25.2 mA. At $10^3$ V/A it overtakes no design up to 100 mA.

![Figure 34](figures/fig20b_benchmark_commercial.png)

*Figure 34. The leading designs against the commercial current amplifiers of Section 2.7: 150-MHz noise band, 100-MHz tone, imbalance servoed to zero. (a) Band noise referred to the photocurrent, with the shot noise of $I_1 + I_2$ in every front end (Eq. (49)); dotted, the shot noise alone. (b) Usable dynamic range (Eq. (28)), with the tone limited by the front end's ceiling or by the light, whichever is lower. Solid: OPA855 and OPA818 at their best SPICE designs at 1 pF and 2 kΩ (Table A6.33), and the high-voltage composite of Section 7.2 (Table A7.7). Dashed: the fixed-gain amplifiers of 20 kV/A at 200 MHz and of 5 kV/A at 400 MHz, and the variable-gain amplifier at $10^2$ V/A in its low-noise mode, with the noise of their datasheets and the pair's 1 pF added (Section 6.11). OPA955 and the pHEMT composite, left out for clarity, are 2.1 and 2.7 dB quieter than OPA855 in the dark and within 0.9 dB of its usable dynamic range from 0.1 mA up. The shaded band is the planned 0.1–10 mA. Values in Tables A6.40 and A6.41.*

**What the comparison means for the receiver.** The instruments that reach 150 MHz take the two corners of the trade between floor and ceiling that Section 6.8 found for the 50-Ω chain. The fixed-gain amplifiers have ceilings 4 to 13 times lower than the designs', and only the 20-kV/A one matches their noise; the variable-gain amplifier at its lowest gain has 13 times OPA855's ceiling and 19–20 dB more noise at 1 mA.
- For the receiver as specified, a small RF signal on 0.1–10 mA, only the 20-kV/A amplifier competes. From 1 mA up it is within 0.4 dB of OPA855, OPA955 and the pHEMT composite and as quiet as OPA818, and its 200 MHz cover the band. Its ±60 µA, however, must hold the tone together with whatever imbalance the trimmer or a servo leaves, and its electronic dynamic range at 1 mA is 22.4 dB below OPA855's.
- For fully modulated light of several milliamperes, the variable-gain amplifier at $10^2$ V/A beats every single op amp, as the 50-Ω chain does from about 1.2 mA up (Section 6.8). A chain with a 2-dB amplifier that compresses at −2 dBm would have the same ceiling with 17.9 dB less noise, and the high-voltage composite of Section 7.2 stays ahead of the instrument up to 25 mA.
- The instruments' advantages are those of a finished product: a characterized response, a 50-Ω output that drives a cable, input protection, and no layout to get right. The 1-pF node that the designs assume needs the photodiodes at the input connector of an instrument as much as at the summing node of a board.
"""

TA26 = r"""*Table A2.6. Commercial current amplifiers of Section 2.7, from their datasheets (Table D.5): the members of a fixed-gain family and the settings of a 200-MHz variable-gain amplifier. Transimpedance and output range into 50 Ω; bandwidth, with the source capacitance at which it is specified; input noise as specified, the output noise divided by the DC transimpedance with the input open but shielded, and the input voltage noise $e_n$; the input current range for linear amplification; how a DC input current is handled; the input impedance at DC; and whether the setting reaches the 150-MHz band of Section 6.11. Every value is in `data/commercial_current_amplifiers.json` with its page. Instruments: three fixed-gain amplifiers and four groups of settings of the variable-gain amplifier (one per row).*

| Instrument and setting | Transimpedance; output into 50 Ω | Bandwidth (source capacitance) | Input noise, input open | Linear input range | DC at the input | Input impedance at DC | In Section 6.11 |
|---|---|---|---|---|---|---|---|
| fixed gain, 5 kV/A | 5 kV/A ± 2 %; ±1.0 V linear, ±1.5 V at most | 400 MHz ± 10 % (2–4 pF); 350 MHz (5–10 pF) | 21 pA/√Hz at 100 MHz, 44 pA/√Hz at 580 MHz (p3); $e_n$ 3.5 nV/√Hz | ±200 µA | trimmer, ±200 µA; bias current 2 µA | 50 Ω ∥ 5 pF | yes |
| fixed gain, 20 kV/A | 20 kV/A ± 2 %; ±1.2 V linear, ±1.7 V at most | 200 MHz ± 10 % (2–4 pF); 170 MHz (5–8 pF) | 4.9 pA/√Hz at 10 MHz, 10.4 pA/√Hz at 200 MHz (p3); $e_n$ 0.9 nV/√Hz | ±60 µA | trimmer, ±100 µA; bias current 12 µA | 56 Ω ∥ 5 pF | yes |
| fixed gain, 50 kV/A | 50 kV/A ± 2 %; ±1.5 V linear, ±1.7 V at most | 100 MHz ± 10 % (2–10 pF); 80 MHz (11–20 pF) | 3.8 pA/√Hz at 10 MHz; $e_n$ 0.9 nV/√Hz | ±30 µA | trimmer, ±40 µA; bias current 12 µA | 56 Ω ∥ 5 pF | no: 100 MHz |
| variable gain, $10^2$ V/A, low noise | $10^2$ V/A ± 1 %; ±1 V linear, 1000 V/µs | 200 MHz; about 200 MHz from 3.5 to 10 pF (p4, curve) | 180 pA/√Hz at 1 MHz; 2.5 µA rms integrated; $e_n$ 2.8 nV/√Hz | ±10 mA | carried within the input range; bias current 20 pA | 50 Ω | yes |
| variable gain, $10^3$ V/A, high speed | $10^3$ V/A ± 1 %; as above | 175 MHz | 155 pA/√Hz at 1 MHz; 1.9 µA rms integrated | ±1 mA | as above | 50 Ω | yes |
| variable gain, $10^3$ V/A low noise and $10^4$ V/A high speed | as above | 80 MHz | 11 and 5.8 pA/√Hz at 1 MHz | ±1 mA and ±0.1 mA | as above | 50 Ω | no: 80 MHz |
| variable gain, $10^4$–$10^7$ V/A low noise and $10^5$–$10^8$ V/A high speed | as above | 14 MHz down to 220 kHz | 1.5–1.8 pA/√Hz at 1 MHz down to 45 fA/√Hz at 10 kHz | ±0.1 mA down to ±10 nA | as above | 60 Ω to 10 kΩ | no |
"""

TA640 = r"""*Table A6.40. The commercial current amplifiers of Section 6.11 on the definitions of Sections 2.1 and 3.8: the dark band noise in 150 MHz, from the datasheet's density as fitted in Section 6.11 with the pair's 1 pF added in power; the ceiling $I_{\max} = I_{\mathrm{pk}}/\sqrt2$ and the photocurrent at which fully modulated light reaches it; the 50-Ω chain of Section 2.1 with the same dark noise and the same ceiling, given by its noise figure and its compression level $P_{\mathrm{eq}}$ (Eq. (5)); the electronic dynamic range (Eq. (50)); and the usable dynamic range (Eq. (28)). 150-MHz noise band, 100-MHz tone, imbalance servoed to zero. A dash: the noise is below that of a 50-Ω termination, so no noise figure matches it. The designs are in Tables A6.33, A6.35 and A6.36. `scripts_archive/benchmark_commercial.py`. Instruments: the four settings that reach 150 MHz (one per row).*

| Instrument and setting | Dark band noise (nA rms) | $I_{\max}$ (mA rms); full modulation up to (mA) | Matching 50-Ω chain: noise figure (dB); $P_{\mathrm{eq}}$ (dBm) | Electronic dynamic range at $I_1 + I_2$ = 0 / 0.1 / 1 / 10 / 20 mA (dB) | Usable dynamic range at $I_1 + I_2$ = 0.1 / 1 / 10 / 20 mA (dB) |
|---|---|---|---|---|---|
| fixed gain, 5 kV/A, 400 MHz | 249.8 | 0.141; 0.20 | 1.0; −36.0 | 55.1 / 54.7 / 52.6 / 45.7 / 42.9 | 48.7 / 52.6 / 45.7 / 42.9 |
| fixed gain, 20 kV/A, 200 MHz | 76.8 | 0.0424; 0.060 | –; −46.5 | 54.8 / 52.3 / 45.2 / 35.7 / 32.7 | 52.3 / 45.2 / 35.7 / 32.7 |
| variable gain, $10^2$ V/A, low noise, 200 MHz | 2205 | 7.07; 10.0 | 19.9; −2.0 | 70.1 / 70.1 / 70.1 / 69.7 / 69.3 | 30.1 / 50.1 / 69.7 / 69.3 |
| variable gain, $10^3$ V/A, high speed, 175 MHz | 1898 | 0.707; 1.00 | 18.6; −22.0 | 51.4 / 51.4 / 51.4 / 50.9 / 50.4 | 31.4 / 51.4 / 50.9 / 50.4 |

*Table A6.41. The leading designs against the commercial current amplifiers: the small-signal advantage $A_c$ of each design over each instrument, the ratio of their band noises in 150 MHz with the shot noise of $I_1 + I_2$ in both (positive: the design is quieter), and the photocurrent above which the variable-gain amplifier at $10^2$ V/A has the larger usable dynamic range. The fixed-gain amplifiers' usable dynamic range is never the larger from 0.1 mA up; below 64 µA (OPA818) and 90 µA (high-voltage composite) the 20-kV/A amplifier's is, because the light limits every tone there and the instrument is the quieter. The variable-gain amplifier at $10^3$ V/A is ahead of no design up to 100 mA. Front ends: those of Table A6.35, with their dark band noise and ceiling (one per row).*

| Design | Dark band noise (nA rms); $I_{\max}$ (mA rms) | $A_c$ over the 5-kV/A fixed-gain amplifier at $I_1 + I_2$ = 0 / 0.1 / 1 / 10 / 20 mA (dB) | $A_c$ over the 20-kV/A fixed-gain amplifier (dB) | $A_c$ over the variable-gain amplifier at $10^2$ V/A (dB) | Variable-gain amplifier at $10^2$ V/A ahead above (mA) |
|---|---|---|---|---|---|
| OPA955 | 38.8; 0.544 | 16.2 / 10.3 / 3.5 / 0.5 / 0.3 | 5.9 / 2.3 / 0.4 / 0.0 / 0.0 | 35.1 / 28.9 / 20.0 / 10.4 / 7.8 | 3.95 |
| OPA855 | 49.6; 0.541 | 14.0 / 9.7 / 3.4 / 0.5 / 0.3 | 3.8 / 1.7 / 0.3 / 0.0 / 0.0 | 33.0 / 28.3 / 19.9 / 10.4 / 7.8 | 3.94 |
| OPA818 | 84.8; 0.803 | 9.4 / 7.5 / 3.0 / 0.5 / 0.2 | −0.9 / −0.5 / −0.1 / 0.0 / 0.0 | 28.3 / 26.1 / 19.5 / 10.4 / 7.8 | 5.12 |
| pHEMT composite (CE3512K2) | 36.5; 0.589 | 16.7 / 10.4 / 3.5 / 0.5 / 0.3 | 6.5 / 2.4 / 0.4 / 0.0 / 0.0 | 35.6 / 29.0 / 20.0 / 10.4 / 7.8 | 4.18 |
| high-voltage composite (OPA859 + THS3491, $G_2$ = 5.5) | 136.5; 3.182 | 5.2 / 4.6 / 2.2 / 0.4 / 0.2 | −5.0 / −3.4 / −0.9 / −0.1 / −0.1 | 24.2 / 23.2 / 18.7 / 10.3 / 7.7 | 25.2 |
"""

TD5 = r"""*Table D.5. Commercial current amplifiers of Sections 2.7 and 6.11, with the revision used; each is identified by its class, transimpedance and bandwidth, and the documents are available from their manufacturer and are not part of this note's repository. The values were typed in with their pages in `data/commercial_current_amplifiers.json`. Instruments: three fixed-gain current amplifiers and one variable-gain current amplifier (one per row).*

| Instrument | Document and revision used | Values read |
|---|---|---|
| fixed-gain current amplifier, 5 kV/A into 50 Ω, 400 MHz | datasheet, revision 4 (18 March 2019) | specifications (p1); frequency response and noise spectrum with their markers (p3); pulse response and a 100-MHz tone of 200 µA peak to peak (p4) |
| fixed-gain current amplifier, 20 kV/A into 50 Ω, 200 MHz | datasheet, revision 4 (18 March 2019) | specifications (p1); frequency response and noise spectrum with their markers (p3); pulse response and a 100-MHz tone of 50 µA peak to peak (p4) |
| fixed-gain current amplifier, 50 kV/A into 50 Ω, 100 MHz | datasheet, revision 4 (18 March 2019) | specifications (p1); frequency response (p3) |
| variable-gain current amplifier, $10^2$–$10^8$ V/A into 50 Ω, up to 200 MHz | datasheet, revision 13 (10 October 2019) | features and block diagram (p1); specifications for every gain setting, with the conditions of the integrated noise (p2); frequency responses at $10^3$ V/A (p3); bandwidth against source capacitance (p4); output, detector bias and supply (p5) |
"""

C25 = r"""25. **The commercial current amplifiers (Sections 2.7 and 6.11).**
    - Their noise is known only as measured with the input open. Section 6.11 adds the pair's 1 pF through each input voltage noise in power; in amplitude it would raise the fixed-gain amplifiers' band noise by 0.6–0.7 dB. A measurement with the pair at the input decides.
    - The fixed-gain datasheets show a 100-MHz tone only up to half and 42 % of the linear input range, and none of the datasheets gives a distortion figure. Their ceilings at 100 MHz are taken as the stated input ranges.
    - The variable-gain amplifier's density is given at 1 MHz only. Its integrated figure implies 0.3–0.9 dB less band noise at $10^2$ V/A if its spectrum is white, and no spectrum is published for that setting.
"""

S94 = r"""**Commercial current amplifiers take the two corners of the same trade (Section 6.11).** The quietest that reaches 150 MHz, a fixed-gain amplifier of 20 kV/A into 50 Ω, has 76.8 nA rms in the band, between OPA855's 49.6 nA and OPA818's 84.8 nA, so for the receiver as specified it comes within 0.4 dB of the best designs from 1 mA up. Its linear input of ±60 µA, however, clips at 42 µA rms, and its usable dynamic range at 1 mA is 45.2 dB against 67.6–69.6 dB. Its 400-MHz sibling of 5 kV/A is, in noise, a 50-Ω chain with a 1.0-dB amplifier, 14.0 dB behind OPA855 in the dark. A 200-MHz variable-gain amplifier at its lowest gain, $10^2$ V/A, carries ±10 mA, 13 times OPA855's ceiling, and overtakes the single op amps for fully modulated light above 3.9–5.1 mA. It is 19–20 dB noisier at 1 mA, though, and the high-voltage composite stays ahead of it up to 25 mA. None of these instruments changes the choice: for a small signal on the DC, OPA855, OPA955 and the pHEMT composite are at least as quiet as any of them with 13 times the ceiling of the quietest, and for large signals the high-voltage composite remains the best front end up to 25 mA.

"""

EDITS = [  # (what, old, new); old must occur exactly once
    ("opening: Chapter 2",
     "single-chip TIAs; and composite front ends. Chapter 3",
     "single-chip TIAs; composite front ends; and commercial current amplifiers, packaged with a fixed or a switched "
     "transimpedance, which serve as a second benchmark. Chapter 3"),
    ("opening: Chapter 6",
     "and against the benchmark, and follows the leading ones to larger feedback resistors, up to the 10 kΩ at which "
     "the companion note takes over.",
     "and against the benchmark, follows the leading ones to larger feedback resistors, up to the 10 kΩ at which the "
     "companion note takes over, and sets them against the commercial current amplifiers."),
    ("opening: the result",
     "and the termination wins for large signals above about 1.2 mA unless the TIA's output swing rises.",
     "and the termination wins for large signals above about 1.2 mA unless the TIA's output swing rises. Commercial "
     "current amplifiers take the same two corners. The quietest that covers 150 MHz, a fixed-gain amplifier of "
     "20 kV/A, comes within 0.4 dB of the best designs from 1 mA up but clips at 42 µA rms, 13 times below OPA855; a "
     "variable-gain amplifier at its lowest gain, $10^2$ V/A, carries 7.1 mA rms and overtakes the single op amps for "
     "fully modulated light above 3.9–5.1 mA, but is 19–20 dB noisier at 1 mA."),
    ("Chapter 2 opening",
     "and composite front ends add a second active device to the op-amp TIA (Section 2.6).",
     "and composite front ends add a second active device to the op-amp TIA (Section 2.6). Packaged commercial "
     "current amplifiers, finally, are what a receiver could use instead of a TIA built for it, and Section 2.7 "
     "introduces them as a second benchmark."),
    ("Section 2.7",
     "ends with the proposed balanced front end (Section 8.10).\n\n---\n\n## 3. TIA theory",
     "ends with the proposed balanced front end (Section 8.10).\n\n" + S27 + "\n---\n\n## 3. TIA theory"),
    ("Chapter 6 opening",
     "Section 6.10 follows the leading parts to larger feedback resistors, up to 10 kΩ, for a pair that carries less light.",
     "Section 6.10 follows the leading parts to larger feedback resistors, up to 10 kΩ, for a pair that carries less "
     "light. Section 6.11 closes the chapter by setting the leading designs against the commercial current amplifiers "
     "of Section 2.7."),
    ("Section 6.11",
     "1.6 dB more noise than our analysis.\n\n---\n\n## 7. Composite front ends",
     "1.6 dB more noise than our analysis.\n\n" + S611 + "\n---\n\n## 7. Composite front ends"),
    ("Section 9.4",
     "For dynamic range at 0.1–10 mA, then, a single op amp is the simplest answer",
     S94 + "For dynamic range at 0.1–10 mA, then, a single op amp is the simplest answer"),
    ("Table A2.6",
     "| ISL55190 | Renesas | 800 MHz (dual), 1.2 nV/√Hz | No product page found; probably discontinued |\n\n"
     "### A3. Tables of Chapter 3: TIA theory",
     "| ISL55190 | Renesas | 800 MHz (dual), 1.2 nV/√Hz | No product page found; probably discontinued |\n\n"
     + TA26 + "\n### A3. Tables of Chapter 3: TIA theory"),
    ("Tables A6.40-A6.41",
     "| OPA843 | 150 MHz, 45°; 7.0 dB; 128 µA | 127 MHz, 45°; 7.3 dB; 92 µA | 97 MHz, 47°; 7.9 dB; 63 µA | 69 MHz, 48°; "
     "9.3 dB; 43 µA |\n\n### A7. Tables of Chapter 7: Composite front ends",
     "| OPA843 | 150 MHz, 45°; 7.0 dB; 128 µA | 127 MHz, 45°; 7.3 dB; 92 µA | 97 MHz, 47°; 7.9 dB; 63 µA | 69 MHz, 48°; "
     "9.3 dB; 43 µA |\n\n" + TA640 + "\n### A7. Tables of Chapter 7: Composite front ends"),
    ("Appendix C item 25",
     "\n\n---\n\n## Appendix D. References",
     "\n" + C25.rstrip("\n") + "\n\n---\n\n## Appendix D. References"),
    ("Table D.5",
     "| THS3001 | TI | SLOS217I (July 1998, revised December 2024) | features (p1) |\n\n### Application notes and articles",
     "| THS3001 | TI | SLOS217I (July 1998, revised December 2024) | features (p1) |\n\n" + TD5
     + "\n### Application notes and articles"),
    ("Appendix E: figures",
     "`fig17`–`fig20` are Figures 23, 26, 28 and 33 (`scripts_archive/make_narrative_figures.py`);",
     "`fig17`–`fig20` are Figures 23, 26, 28 and 33 (`scripts_archive/make_narrative_figures.py`); `fig20b` is "
     "Figure 34 (`scripts_archive/benchmark_commercial.py --figure`);"),
    ("Appendix E: datasheets",
     "`hv_output_stage/` the high-voltage amplifiers of Section 7.2 (Table D.4) |",
     "`hv_output_stage/` the high-voltage amplifiers of Section 7.2 (Table D.4), and `commercial_current_amplifiers/` "
     "the instruments of Section 2.7 (Table D.5) |"),
    ("Appendix E: data file",
     "| `data/integrated_tias.json` | the single-chip TIA records of Section 6.7 (Table A6.34), with page and figure citations |",
     "| `data/integrated_tias.json` | the single-chip TIA records of Section 6.7 (Table A6.34), with page and figure citations |\n"
     "| `data/commercial_current_amplifiers.json` | the commercial current amplifiers of Sections 2.7 and 6.11 (Tables A2.6 "
     "and D.5), with the page of every value |"),
    ("Appendix E: results file",
     "from `scripts_archive/benchmark_50ohm.py`, whose `--tables` option prints the table rows |",
     "from `scripts_archive/benchmark_50ohm.py`, whose `--tables` option prints the table rows |\n"
     "| `data/results/benchmark_commercial.json` | the commercial current amplifiers against the leading designs "
     "(Section 6.11; Tables A6.40 and A6.41), from `scripts_archive/benchmark_commercial.py`, whose `--tables` option "
     "prints the table rows and whose `--figure` option draws Figure 34 |"),
    ("Appendix E: scripts",
     "use `benchmark_50ohm.py` and `make_narrative_figures.py`;",
     "use `benchmark_50ohm.py` and `make_narrative_figures.py`, and the commercial current amplifiers of Section 6.11 "
     "`benchmark_commercial.py`;"),
]


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    path, expected, dry = Path(sys.argv[1]), sys.argv[2], "--dry-run" in sys.argv
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != expected:
        sys.exit(f"{path.name} has hash {digest}, not {expected}; nothing written")
    text = raw.decode("utf-8")
    if "\r\n" in text:
        sys.exit("the note has CRLF line endings; expected LF")
    ok = True
    for what, old, new in EDITS:
        n = text.count(old)
        print(f"{'ok ' if n == 1 else 'BAD'} {what}: {n}")
        ok &= n == 1
        if n == 1:
            text = text.replace(old, new)
    if not ok:
        sys.exit("an anchor did not occur exactly once; nothing written")
    if dry:
        print("dry run; nothing written")
        return
    new = text.encode("utf-8")
    path.write_bytes(new)
    print(f"written; new hash {hashlib.sha256(new).hexdigest()[:12]}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
