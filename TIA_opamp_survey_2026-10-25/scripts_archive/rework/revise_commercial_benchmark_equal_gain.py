"""Turn the comparison with the commercial current amplifiers into one at equal gain (Section 6.11, its figure and
tables, and the passages that point to it).

The first version (add_commercial_benchmark.py) set the note's 2-kOhm designs against each instrument at the
instrument's own gain. This edit replaces it by single-stage TIAs built for the same gain
into the same 50-ohm load, R_F = 2 x the quoted transimpedance, with the bandwidth compared at each gain rather
than against a 150-MHz band: Section 6.11 and Figure 34's caption are rewritten, Tables A6.40 and A6.41 replaced,
Table A2.6 extended to every setting compared, and the sentences of Section 2.7, the opening, the opening of
Chapter 6, Section 9.4, Appendix C item 25, Table D.5 and Appendix E that described the first version are brought
in line. The numbers come from benchmark_commercial.py (its printout and --tables).

Usage: python revise_commercial_benchmark_equal_gain.py NOTE EXPECTED_HASH [--dry-run]

The note is written only if it has the given hash and every anchor occurs exactly once; the section and the table
blocks are replaced between their headings or captions and the next heading.
"""
import hashlib
import sys
from pathlib import Path

S611 = r"""### 6.11 How the designs compare with commercial current amplifiers

A commercial current amplifier is what a receiver can use instead of a TIA built for it, so the fair test of a design is how it does when it is built for the same job: the same gain into the same load. This section builds, for each instrument setting of Section 2.7, a single-stage TIA of that gain with the rules of this note, and compares their bandwidths, their noise in the band both cover, their ceilings and their dynamic ranges. Tables A6.40 and A6.41 give the numbers and Figure 34 draws them; `scripts_archive/benchmark_commercial.py` computes them from the datasheet values in `data/commercial_current_amplifiers.json`.

**The same gain.** The instruments' transimpedance $G_{50}$ is specified into a 50-Ω load from a 50-Ω output resistance, so into a high-impedance load they have $2G_{50}$. A TIA that drives the same load through the 50-Ω back-termination of Figure 1 has $R_F/2$ into it, while its op amp drives 100 Ω. The same gain into the same load therefore takes $R_F = 2G_{50}$: 200 Ω for $10^2$ V/A, 2 kΩ for $10^3$ V/A, 10 kΩ for 5 kV/A, 20 kΩ for $10^4$ V/A, 40 kΩ for 20 kV/A and 100 kΩ for 50 kV/A. We compare every setting whose matched $R_F$ lies in this range: the three fixed-gain members, and the variable-gain amplifier at $10^2$ V/A in its low-noise mode and at $10^3$ and $10^4$ V/A in both modes. Its settings from $10^5$ V/A up, with 14 MHz and less, would need 200 kΩ to 200 MΩ, the range of the companion note.

**Our design at each gain is a single stage.** At each matched $R_F$, each of the ten amplifiers carried forward gets the robust design of Section 6.10 on the 1-pF node with 0.35 pF of board capacitance and 0.1 pF across $R_F$, close to the parasitic alone (Table 1.1): the widest bandwidth with at least 45° of phase margin and at most 1 dB of peaking, without capacitance added at the input unless that is the only way to reach 45° (Section 1.5). Table A6.41 lists these designs. The widest of them, evaluated over a finer grid of $R_F$, is the bandwidth that a single stage reaches at each gain (Figure 34(a)).

**What is compared.** If some of our designs reach the instrument's bandwidth, the common band $B_c$ is that bandwidth, and the quietest of those designs over it is compared. If none reaches it, every design that keeps at least two thirds of the widest design's bandwidth is compared over its own bandwidth, and two are reported: the widest, and the one with the largest noise advantage. The two-thirds limit keeps the comparison near the edge of what a single stage reaches, rather than trading half the bandwidth for a fraction of a decibel. OPA955 is preproduction, so where it is the design compared, the best production part is given beside it. Over the common band:
- the noise is input-referred and in the dark, integrated from 10 kHz to $B_c$: ours from Eq. (19), the instrument's from its datasheet as described next;
- the ceiling is the instrument's input range for linear amplification, and for our design the amplitude of Eq. (26) into 100 Ω at a tone of $2B_c/3$, the ratio of the 100-MHz tone to the 150-MHz band elsewhere in this note, divided by $\lvert Z_T\rvert$ at the tone;
- the dynamic range is that of Eq. (50) over $B_c$, in the dark. The shot noise of a photocurrent adds to every front end alike and shrinks every difference, as in Section 6.8.

**The instruments' noise.** Each fixed-gain datasheet prints its spectrum with two markers (p3), and we fit it with a white part and a part that grows as $f^2$, the form of Eq. (19):

$$
S_{\mathrm{open}}(f) = s_0 + s_2 f^2,
\qquad
s_2 = \frac{i_2^2 - i_1^2}{f_2^2 - f_1^2},
\qquad
s_0 = i_1^2 - s_2 f_1^2,
$$

where $i_1$ and $i_2$ are the input-referred densities at the marker frequencies $f_1$ and $f_2$. For the 5-kV/A amplifier the markers read 102.95 and 219.73 nV/√Hz at the output, that is $i_1$ = 20.59 pA/√Hz at 100 MHz and $i_2$ = 43.95 pA/√Hz at 580 MHz. Then $s_2$ = (43.95² − 20.59²)/(580² − 100²) pA²/(Hz·MHz²) = $4.62\times10^{-3}$ pA²/(Hz·MHz²) and $s_0$ = 20.59² − $4.62\times10^{-3}$ × 100² = 377.7 pA²/Hz, so the white part is 19.4 pA/√Hz and the density at 150 MHz is 21.9 pA/√Hz, within the reading of the plotted spectrum. The 20-kV/A member gives a white part of 4.81 pA/√Hz from 4.83 and 10.40 pA/√Hz at 10 and 200 MHz, and the 50-kV/A member 3.77 pA/√Hz from 3.79 and 5.46 pA/√Hz at 10 and 100 MHz. The datasheets of the first two also give an integrated noise, 4 and 1.0 µA peak to peak, which is 0.667 and 0.167 µA rms with the factor of six between peak to peak and rms that the variable-gain datasheet states (p2); the fits reach these values when integrated up to 539 and 308 MHz, 1.35 and 1.54 times the bandwidths, about the noise bandwidth of a response that rolls off there.

The variable-gain datasheet gives only a density at 1 MHz and an integrated figure, measured over three times the bandwidth through a first-order filter (p2). For a white spectrum, the integrated figure corresponds to 163–174 pA/√Hz at $10^2$ V/A and 132–141 pA/√Hz at $10^3$ V/A in the high-speed mode, close to the spot values of 180 and 155 pA/√Hz; each range spans a single-pole and a second-order response. At $10^3$ V/A in the low-noise mode and at $10^4$ V/A in its two modes, it corresponds to 28.8–30.8, 24.7–26.4 and 6.16–6.57 pA/√Hz, 2.6 to 4.6 times the spot values of 11, 5.8 and 1.8 pA/√Hz. There the density rises across the band, as the voltage noise acting on the input capacitance makes it (Eq. (19)). We therefore take white noise at the spot density as the lower estimate of its band noise and the integrated figure as the upper one.

The pair's 1 pF adds a current $e_n\,2\pi fC_D$ at the input, with $e_n$ the input voltage noise of each datasheet: 3.5 nV/√Hz for the 5-kV/A member, 0.9 nV/√Hz for the other two and 2.8 nV/√Hz for the variable-gain amplifier. We add it in power, which favours the instruments. Added in amplitude, as it would be if the measured density were that same voltage noise acting on the input's own capacitance, it would raise the fixed-gain amplifiers' band noise by a further 0.1–1.0 dB (Table A6.40).

**Bandwidth (Figure 34(a)).** A single stage reaches 1238 MHz at 200 Ω (OPA855, with 4 pF added at its input), 737 MHz at 2 kΩ (OPA858), 232 MHz at 10 kΩ (OPA955), 98 MHz at 20 kΩ (OPA818), 59 MHz at 40 kΩ (OPA818) and 22.5 MHz at 100 kΩ (OPA846). From about 3 kΩ up it follows the pole of $R_F$ with 0.1 pF, 1.2–1.6 times above it, because the robust rule allows 1 dB of peaking.
- **A single stage is wider than the variable-gain amplifier at every gain compared.** Its settings up to $10^4$ V/A need 20 kΩ or less, and there a single stage has 6.2 times its 200 MHz at $10^2$ V/A, 4.2 and 9.2 times its 175 and 80 MHz at $10^3$ V/A, and 1.2 and 7.0 times its 80 and 14 MHz at $10^4$ V/A.
- **The fixed-gain amplifiers are wider than a single stage at their gains.** They have 400 against 232 MHz at 5 kV/A, 200 against 59 MHz at 20 kV/A and 100 against 22.5 MHz at 50 kV/A, 1.7 to 4.4 times more. A single stage reaches their bandwidths only up to 6.1, 11.1 and 19.7 kΩ, that is 3.0, 5.6 and 9.8 kV/A into 50 Ω. To match these instruments in both gain and bandwidth, the rest of the gain, a factor of 1.65, 3.6 and 5.1, has to come from a voltage amplifier after the TIA. Such a stage cannot lower the TIA's noise, and its own noise only adds to it, but it is the only way to have both, because the pole of $R_F$ with its parasitic capacitance caps any single stage.

**Noise (Figure 34(b)).** Over the common band, every design compared is quieter than the instrument, by 5.5–31.4 dB:
- **$10^2$ V/A, low noise, 200 MHz.** OPA856 at 200 Ω has 10.8 pA/√Hz averaged over the band, near the 9.07 pA/√Hz of the resistor, against 180 pA/√Hz: 24.4 dB.
- **$10^3$ V/A, high speed, 175 MHz.** OPA855 at 2 kΩ has 4.16 against 155 pA/√Hz. The instrument's 155 pA/√Hz × $\sqrt{175\ \mathrm{MHz} - 10\ \mathrm{kHz}}$ = 2051 nA rms stands against the 55.0 nA that Eq. (19) gives for OPA855, so the advantage is $20\log_{10}(2051/55.0)$ = 31.4 dB.
- **$10^3$ V/A, low noise, 80 MHz.** OPA955, with 3 pF added at its input, has 3.24 against 11.0–31.3 pA/√Hz, 10.6–19.7 dB; OPA858, the best production part, 9.9–18.9 dB.
- **5 kV/A.** OPA955 over its own 232 MHz has 2.23 against 21.7 pA/√Hz, 19.8 dB; OPA855 over its 200 MHz, 16.1 dB.
- **$10^4$ V/A, high speed, 80 MHz.** OPA955 has 1.22 against 5.9–26.9 pA/√Hz, 13.6–26.8 dB; OPA858, 9.9–23.1 dB.
- **$10^4$ V/A, low noise, 14 MHz.** OPA858 has 0.96 against 1.8–6.7 pA/√Hz, 5.5–16.8 dB, and lies within 0.5 dB of the resistor's own 0.91 pA/√Hz.
- **20 kV/A.** Over about 42 MHz, OPA955 has 0.91 and OPA858 1.07 against 4.9 pA/√Hz, 14.7 and 13.3 dB. The widest design, OPA818 over 59 MHz, has 1.87 against 5.06 pA/√Hz, 8.6 dB.
- **50 kV/A.** Over 15.9 MHz, OPA858 has 0.52 against 3.79 pA/√Hz, 17.2 dB. The widest design, OPA846 over 22.5 MHz, has 2.88 against 3.81 pA/√Hz, only 2.4 dB, because at 100 kΩ its bipolar input's current noise, about 2.8 pA/√Hz, is seven times the resistor's 0.41 pA/√Hz.

![Figure 34](figures/fig20b_benchmark_commercial.png)

*Figure 34. Single-stage TIAs against the commercial current amplifiers of Section 2.7 at equal gain into a 50-Ω load, which takes $R_F$ = 2 × the instrument's transimpedance with a 50-Ω back-termination; 1-pF node with 0.35 pF of board capacitance and 0.1 pF across $R_F$. (a) −3 dB bandwidth: the widest robust single stage among the ten amplifiers carried forward at each gain (solid; Section 6.10's rule, with capacitance added at the input only where needed), the pole of $R_F$ with 0.1 pF (dashed), and each instrument setting (open markers). (b) Input-referred noise in the dark, averaged over the band that each instrument and the design compared with it both cover (Section 6.11): the instrument (open markers; for the variable-gain amplifier a bar from white noise at its 1-MHz density to its integrated figure), the design compared (filled markers of the same shape) and the Johnson noise of the matched $R_F$ (dotted). Squares: fixed-gain amplifiers; circles and triangles: the variable-gain amplifier's low-noise and high-speed modes, drawn slightly apart where both share a gain. Values in Tables A6.40 and A6.41.*

**Ceiling and dynamic range.** At equal gain the ceiling is set by the output stage. The instruments deliver ±1.0–1.5 V into 50 Ω. The 5-V op amps swing 1.45 V into 100 Ω, that is 0.725 V at the 50-Ω load, so from 2 kΩ up their ceiling at the same gain is 1.4–4.9 dB below the instrument's: at $10^3$ V/A, OPA855 carries 1.45 V / 2037 Ω = 712 µA against 1 mA. The ±5-V parts swing more, OPA818 5.4 V and OPA846 4.3 V into 100 Ω, and lie above the instruments: at 20 kV/A, OPA818 carries 145 against 60 µA. At 200 Ω, OPA856 is held to 0.42 V at the 133-MHz tone by the 350 V/µs of its datasheet's table, which gives 2.06 mA against 10 mA; the 2750 V/µs of its text would lift it to its swing, about 7.1 mA. The noise advantage outweighs the lower ceilings everywhere, and over the common band our designs have 2.6–28.4 dB more dynamic range in the dark (Table A6.40). At $10^3$ V/A in the high-speed mode, for example, $20\log_{10}\big(712\ \mathrm{\mu A}/\sqrt2/55.0\ \mathrm{nA}\big)$ = 79.2 dB stands against $20\log_{10}\big(1\ \mathrm{mA}/\sqrt2/2051\ \mathrm{nA}\big)$ = 50.8 dB.

**What the comparison shows.** Built for the same gain, a single-stage TIA designed by the rules of this note is quieter than every instrument setting compared, by 5.5–31.4 dB in the band both cover, and has 2.6–28.4 dB more dynamic range in the dark, although from 2 kΩ up a 5-V op amp leaves its ceiling 1.4–4.9 dB lower. In bandwidth a single stage beats the variable-gain amplifier at every gain compared, up to 20 kΩ. The fixed-gain amplifiers keep 100–400 MHz at gains where the pole of $R_F$ holds a single stage to 22.5–232 MHz; a single stage reaches their bandwidths only up to 6.1–19.7 kΩ, and only a voltage amplifier after a smaller $R_F$ can match them, at some cost in noise. The instruments' remaining advantages are those of a finished product: a characterized response, a 50-Ω output that drives a cable, input protection, a gain that can be switched, and no layout to get right. The 1-pF node that the designs assume needs the photodiodes at the input connector of an instrument as much as at the summing node of a board.
"""

TA26 = r"""*Table A2.6. Commercial current amplifiers of Section 2.7, from their datasheets (Table D.5): the members of a fixed-gain family and the settings of a 200-MHz variable-gain amplifier. Transimpedance and output range into 50 Ω; bandwidth, with the source capacitance at which it is specified; input noise as specified, the output noise divided by the DC transimpedance with the input open but shielded, and the input voltage noise $e_n$; the input current range for linear amplification; how a DC input current is handled; the input impedance at DC; and the feedback resistor, twice the transimpedance, at which Section 6.11 compares a single-stage TIA of the same gain. Every value is in `data/commercial_current_amplifiers.json` with its page. Instruments: three fixed-gain amplifiers and six groups of settings of the variable-gain amplifier (one per row).*

| Instrument and setting | Transimpedance; output into 50 Ω | Bandwidth (source capacitance) | Input noise, input open | Linear input range | DC at the input | Input impedance at DC | Compared in Section 6.11 at $R_F$ |
|---|---|---|---|---|---|---|---|
| fixed gain, 5 kV/A | 5 kV/A ± 2 %; ±1.0 V linear, ±1.5 V at most | 400 MHz ± 10 % (2–4 pF); 350 MHz (5–10 pF) | 21 pA/√Hz at 100 MHz, 44 pA/√Hz at 580 MHz (p3); $e_n$ 3.5 nV/√Hz | ±200 µA | trimmer, ±200 µA; bias current 2 µA | 50 Ω ∥ 5 pF | 10 kΩ |
| fixed gain, 20 kV/A | 20 kV/A ± 2 %; ±1.2 V linear, ±1.7 V at most | 200 MHz ± 10 % (2–4 pF); 170 MHz (5–8 pF) | 4.9 pA/√Hz at 10 MHz, 10.4 pA/√Hz at 200 MHz (p3); $e_n$ 0.9 nV/√Hz | ±60 µA | trimmer, ±100 µA; bias current 12 µA | 56 Ω ∥ 5 pF | 40 kΩ |
| fixed gain, 50 kV/A | 50 kV/A ± 2 %; ±1.5 V linear, ±1.7 V at most | 100 MHz ± 10 % (2–10 pF); 80 MHz (11–20 pF) | 3.8 pA/√Hz at 10 MHz, 5.5 pA/√Hz at 100 MHz (p3); $e_n$ 0.9 nV/√Hz | ±30 µA | trimmer, ±40 µA; bias current 12 µA | 56 Ω ∥ 5 pF | 100 kΩ |
| variable gain, $10^2$ V/A, low noise | $10^2$ V/A ± 1 %; ±1 V linear, 1000 V/µs | 200 MHz; about 200 MHz from 3.5 to 10 pF (p4, curve) | 180 pA/√Hz at 1 MHz; 2.5 µA rms integrated; $e_n$ 2.8 nV/√Hz | ±10 mA | carried within the input range; bias current 20 pA | 50 Ω | 200 Ω |
| variable gain, $10^3$ V/A, high speed | $10^3$ V/A ± 1 %; as above | 175 MHz | 155 pA/√Hz at 1 MHz; 1.9 µA rms integrated | ±1 mA | as above | 50 Ω | 2 kΩ |
| variable gain, $10^3$ V/A, low noise | as above | 80 MHz | 11 pA/√Hz at 1 MHz; 280 nA rms integrated | ±1 mA | as above | 50 Ω | 2 kΩ |
| variable gain, $10^4$ V/A, high speed | as above | 80 MHz | 5.8 pA/√Hz at 1 MHz; 240 nA rms integrated | ±0.1 mA | as above | 50 Ω | 20 kΩ |
| variable gain, $10^4$ V/A, low noise | as above | 14 MHz | 1.8 pA/√Hz at 1 MHz; 25 nA rms integrated | ±0.1 mA | as above | 60 Ω | 20 kΩ |
| variable gain, $10^5$–$10^7$ V/A low noise and $10^5$–$10^8$ V/A high speed | as above | 14 MHz down to 220 kHz | 1.5 pA/√Hz at 1 MHz down to 45 fA/√Hz at 10 kHz | ±10 µA down to ±10 nA | as above | 60 Ω to 10 kΩ | not compared: 200 kΩ and more |
"""

TA640 = r"""*Table A6.40. Commercial current amplifiers against single-stage TIAs of the same gain into a 50-Ω load (Section 6.11). The matched $R_F$ is twice the instrument's transimpedance; the bandwidths are the instrument's and that of the widest single stage at that $R_F$ (Table A6.41); the design compared is the quietest over the instrument's bandwidth where some design reaches it, and otherwise, over its own bandwidth, the one with the largest advantage among those that keep two thirds of the widest design's bandwidth, with the widest design in a sub-row; OPA955 is preproduction, so the best production part follows it. The band noise is input-referred, over 10 kHz to the band $B_c$, in the dark: the instrument's from its datasheet with the pair's 1 pF added in power, a range for the variable-gain amplifier from white noise at its 1-MHz density to its integrated figure, and ours from Eq. (19). Added in amplitude instead, the pair's 1 pF would raise the fixed-gain amplifiers' noise by 0.84–0.95 dB at 5 kV/A, 0.20–0.28 dB at 20 kV/A and 0.10–0.14 dB at 50 kV/A. The peak input current is the instrument's input range for linear amplification and ours from Eq. (26) into 100 Ω at a tone of $2B_c/3$; the dynamic range is that of Eq. (50) over $B_c$. Where no single stage reaches the instrument's bandwidth, it does so up to 6.1 kΩ (5 kV/A), 11.1 kΩ (20 kV/A) and 19.7 kΩ (50 kV/A), and a voltage gain of 1.65, 3.6 and 5.1 would have to follow. 1-pF node, 0.35 pF of board capacitance, 0.1 pF across $R_F$. `scripts_archive/benchmark_commercial.py`. Instruments: every setting of Table A2.6 whose matched $R_F$ lies between 200 Ω and 100 kΩ (one per row, with sub-rows).*

| Instrument and setting | Matched $R_F$ | Bandwidth: instrument; widest single stage (MHz) | Design compared; band $B_c$ (MHz) | Band noise: instrument; ours (nA rms) | Advantage (dB) | Peak input current: instrument; ours (µA) | Dark dynamic range: instrument; ours (dB) |
|---|---|---|---|---|---|---|---|
| variable gain, $10^2$ V/A, low noise, 200 MHz | 200 Ω | 200; 1238 (OPA855) | OPA856; 200 | 2546; 153 | 24.4 | 10000; 2056 | 68.9; 79.6 |
| variable gain, $10^3$ V/A, high speed, 175 MHz | 2 kΩ | 175; 737 (OPA858) | OPA855; 175 | 2051; 55.0 | 31.4 | 1000; 712 | 50.8; 79.2 |
| variable gain, $10^3$ V/A, low noise, 80 MHz | 2 kΩ | 80.0; 737 (OPA858) | OPA955 (input C added); 80.0 | 98.6–280; 29.0 | 10.6–19.7 | 1000; 727 | 68.0–77.1; 85.0 |
| the same, best production part | | | OPA858; 80.0 | 98.6–280; 31.7 | 9.9–18.9 | 1000; 710 | 68.0–77.1; 84.0 |
| fixed gain, 5 kV/A, 400 MHz | 10 kΩ | 400; 232 (OPA955) | OPA955; 232 | 330; 34.0 | 19.8 | 200; 170 | 52.6; 71.0 |
| the same, best production part | | | OPA855; 200 | 299; 47.0 | 16.1 | 200; 166 | 53.5; 68.0 |
| variable gain, $10^4$ V/A, high speed, 80 MHz | 20 kΩ | 80.0; 98.3 (OPA818) | OPA955; 80.0 | 52.4–240; 10.9 | 13.6–26.8 | 100; 83.4 | 49.4–62.6; 74.6 |
| the same, best production part | | | OPA858; 80.0 | 52.4–240; 16.7 | 9.9–23.1 | 100; 82.2 | 49.4–62.6; 70.8 |
| variable gain, $10^4$ V/A, low noise, 14 MHz | 20 kΩ | 14.0; 98.3 (OPA818) | OPA858; 14.0 | 6.75–25.0; 3.59 | 5.5–16.8 | 100; 71.6 | 69.0–80.4; 83.0 |
| fixed gain, 20 kV/A, 200 MHz | 40 kΩ | 200; 59.3 (OPA818) | OPA955; 42.1 | 32.0; 5.88 | 14.7 | 60.0; 43.6 | 62.4; 74.4 |
| the same, best production part | | | OPA858; 41.6 | 31.8; 6.90 | 13.3 | 60.0; 42.7 | 62.5; 72.8 |
| the same, widest design | | | OPA818; 59.3 | 39.0; 14.4 | 8.6 | 60.0; 145 | 60.7; 77.1 |
| fixed gain, 50 kV/A, 100 MHz | 100 kΩ | 100; 22.5 (OPA846) | OPA858; 15.9 | 15.1; 2.08 | 17.2 | 30.0; 17.1 | 63.0; 75.3 |
| the same, widest design | | | OPA846; 22.5 | 18.1; 13.7 | 2.4 | 30.0; 46.7 | 61.4; 67.7 |

*Table A6.41. Single-stage designs at the matched feedback resistors of Table A6.40: for each amplifier carried forward, the robust design of Section 6.10 (the widest bandwidth with at least 45° of phase margin and at most 1 dB of peaking; capacitance added at the input only where no design reaches 45° without it, up to 8 pF) on the 1-pF node with 0.35 pF of board capacitance and 0.1 pF across $R_F$. Each cell gives the −3 dB bandwidth and the phase margin, and the input-referred noise in the dark averaged over 10 kHz to that bandwidth, in pA/√Hz; for comparison, the Johnson noise of $R_F$ is 9.07, 2.87, 1.28, 0.91, 0.64 and 0.41 pA/√Hz at 200 Ω, 2, 10, 20, 40 and 100 kΩ. "No robust design": none even with 8 pF added. Each open-loop curve as plotted. Amplifiers: the ten carried forward (one per row).*

| Part | 200 Ω | 2 kΩ | 10 kΩ | 20 kΩ | 40 kΩ | 100 kΩ |
|---|---|---|---|---|---|---|
| OPA855 | 1238 MHz, 45°; 33.5; input C added | 706 MHz, 49°; 6.99 | 200 MHz, 70°; 3.32 | 90.3 MHz, 80°; 2.85 | 41.8 MHz, 85°; 2.70 | 15.9 MHz, 89°; 2.63 |
| OPA955 | no robust design | 466 MHz, 45°; 8.35; input C added | 232 MHz, 55°; 2.23 | 93.3 MHz, 63°; 1.27 | 42.1 MHz, 68°; 0.906 | 16.0 MHz, 71°; 0.699 |
| LMH6629 (COMP HI) | no robust design | 276 MHz, 45°; 6.47 | 120 MHz, 49°; 3.62 | 83.7 MHz, 51°; 3.14 | 55.6 MHz, 55°; 2.86 | 20.8 MHz, 71°; 2.66 |
| OPA856 | 604 MHz, 46°; 13.3 | 231 MHz, 47°; 4.46 | 105 MHz, 51°; 3.00 | 74.5 MHz, 51°; 2.78 | 51.9 MHz, 53°; 2.67 | 20.9 MHz, 70°; 2.59 |
| OPA858 | 1125 MHz, 45°; 94.3; input C added | 737 MHz, 48°; 15.5 | 200 MHz, 71°; 4.24 | 89.6 MHz, 80°; 2.04 | 41.6 MHz, 85°; 1.07 | 15.9 MHz, 88°; 0.522 |
| OPA859 | 582 MHz, 51°; 28.8 | 211 MHz, 53°; 7.17 | 95.8 MHz, 56°; 2.97 | 68.3 MHz, 56°; 2.07 | 45.4 MHz, 61°; 1.38 | 19.1 MHz, 78°; 0.657 |
| THS4304 | 655 MHz, 46°; 27.7 | 191 MHz, 56°; 6.64 | 85.8 MHz, 56°; 3.32 | 60.1 MHz, 56°; 2.71 | 42.6 MHz, 55°; 2.37 | 21.2 MHz, 67°; 2.11 |
| OPA818 | no robust design | 159 MHz, 46°; 15.7; input C added | 136 MHz, 45°; 4.32 | 98.3 MHz, 47°; 3.07 | 59.3 MHz, 55°; 1.87 | 19.5 MHz, 69°; 0.706 |
| OPA846 | no robust design | 116 MHz, 45°; 8.39; input C added | 91.0 MHz, 46°; 3.78 | 63.8 MHz, 47°; 3.31 | 43.8 MHz, 49°; 3.05 | 22.5 MHz, 60°; 2.88 |
| OPA843 | no robust design | 150 MHz, 45°; 6.29 | 69.1 MHz, 48°; 3.65 | 49.4 MHz, 49°; 3.24 | 34.6 MHz, 50°; 3.02 | 21.2 MHz, 54°; 2.88 |
"""

C25 = r"""25. **The commercial current amplifiers (Sections 2.7 and 6.11).**
    - Their noise is known only as measured with the input open. Section 6.11 adds the pair's 1 pF through each input voltage noise in power; in amplitude it would raise the fixed-gain amplifiers' band noise by 0.1–1.0 dB. A measurement with the pair at the input decides.
    - The variable-gain amplifier's density is given at 1 MHz only. At $10^3$ V/A in the low-noise mode and at $10^4$ V/A its integrated figure implies 2.6 to 4.6 times that density on average, so its band noise is carried as a range; no spectrum is published.
    - The fixed-gain datasheets show a 100-MHz tone only up to half and 42 % of the linear input range, and none of the datasheets gives a distortion figure. Their ceilings are taken as the stated input ranges.
    - The single stages of Section 6.11 come from our analytical model, with its limits (Section 9.5): the bipolar parts' current noise is held at its white level, and the designs at 20–100 kΩ were not run in SPICE. The OPA856 design at 200 Ω takes the 350 V/µs of its datasheet's table, which its text contradicts with 2750 V/µs.
"""

S94 = r"""**Against commercial current amplifiers of the same gain, a single stage wins in noise and loses bandwidth only to the fixed-gain instruments (Section 6.11).** Matching an instrument's gain into 50 Ω takes $R_F$ = 2 × its quoted transimpedance with a 50-Ω back-termination. Built that way with the rules of this note, a single stage is quieter than every setting compared, from 200 Ω to 100 kΩ, by 5.5–31.4 dB in the band both cover, and has 2.6–28.4 dB more dynamic range in the dark, although from 2 kΩ up a 5-V op amp's swing leaves its ceiling 1.4–4.9 dB lower. It is also wider than the variable-gain instrument at every gain compared. The fixed-gain instruments, with 400, 200 and 100 MHz at 5, 20 and 50 kV/A, are 1.7–4.4 times wider than a single stage's 232, 59 and 22.5 MHz, and matching them needs a voltage amplifier after an $R_F$ of at most 6.1, 11.1 and 19.7 kΩ, which can only add noise.

"""

SECTION_EDITS = [  # (what, old, new); old must occur exactly once
    ("opening: the result",
     " Commercial current amplifiers take the same two corners. The quietest that covers 150 MHz, a fixed-gain amplifier of "
     "20 kV/A, comes within 0.4 dB of the best designs from 1 mA up but clips at 42 µA rms, 13 times below OPA855; a "
     "variable-gain amplifier at its lowest gain, $10^2$ V/A, carries 7.1 mA rms and overtakes the single op amps for "
     "fully modulated light above 3.9–5.1 mA, but is 19–20 dB noisier at 1 mA.",
     " Against commercial current amplifiers built for the same gain, a single stage designed by these rules is "
     "5.5–31.4 dB quieter in the band both cover and has more dynamic range at every setting compared. It is also wider "
     "than the variable-gain instrument at every gain compared, but the fixed-gain instruments keep 100–400 MHz at gains "
     "where a single stage reaches 22.5–232 MHz, which only a voltage amplifier after a smaller feedback resistor could "
     "match."),
    ("opening: Chapter 6",
     "up to the 10 kΩ at which the companion note takes over, and sets them against the commercial current amplifiers.",
     "up to the 10 kΩ at which the companion note takes over, and sets single-stage designs against commercial current "
     "amplifiers of the same gain."),
    ("Chapter 6 opening",
     "Section 6.11 closes the chapter by setting the leading designs against the commercial current amplifiers of Section 2.7.",
     "Section 6.11 closes the chapter by setting single-stage designs against the commercial current amplifiers of "
     "Section 2.7, at the same gain."),
    ("Section 2.7: the 50-kV/A member",
     "The 50-kV/A member misses the 150-MHz band and is not compared. ",
     ""),
    ("Section 2.7: the variable-gain bandwidths",
     "Only two settings reach 150 MHz: $10^2$ V/A in the low-noise mode, with 200 MHz, and $10^3$ V/A in the high-speed "
     "mode, with 175 MHz; every other setting has 80 MHz or less (p2). Its output swings ±1 V into 50 Ω for linear "
     "amplification, so its maximum input current is ±10 mA at $10^2$ V/A and ±1 mA at $10^3$ V/A,",
     "Its bandwidth falls as the gain rises, from 200 MHz at $10^2$ V/A in the low-noise mode and 175 MHz at $10^3$ V/A "
     "in the high-speed mode to 220 kHz at $10^7$ V/A (low noise) and $10^8$ V/A (high speed) (p2). Its output swings "
     "±1 V into 50 Ω for linear amplification, so its maximum input current is ±10 mA at $10^2$ V/A and falls tenfold "
     "with each decade of gain,"),
    ("Section 2.7: the variable-gain noise",
     "The variable-gain datasheet gives one density per setting, 180 pA/√Hz at $10^2$ V/A and 155 pA/√Hz at $10^3$ V/A, "
     "both measured at 1 MHz, and an integrated figure measured over three times the bandwidth (p2).",
     "The variable-gain datasheet gives one density per setting, measured at 1 MHz for the settings of 14 MHz and more "
     "and at 10 kHz above them, and an integrated figure measured over three times the bandwidth through a first-order "
     "filter (p2). At $10^2$ V/A (180 pA/√Hz) and at $10^3$ V/A in the high-speed mode (155 pA/√Hz) the two agree with a "
     "flat spectrum; at $10^3$ V/A in the low-noise mode and at $10^4$ V/A the integrated figure implies 2.6 to 4.6 times "
     "the spot density, as a density that rises with frequency would make it (Section 6.11)."),
    ("Section 2.7: closing pointer",
     "Section 6.11 sets the leading designs against the four settings that reach 150 MHz, on the definitions of Section 2.1.",
     "Section 6.11 compares each of these instruments with a single-stage TIA built for the same gain by the rules of this "
     "note."),
    ("Table D.5: the 50-kV/A member",
     "| fixed-gain current amplifier, 50 kV/A into 50 Ω, 100 MHz | datasheet, revision 4 (18 March 2019) | specifications (p1); frequency response (p3) |",
     "| fixed-gain current amplifier, 50 kV/A into 50 Ω, 100 MHz | datasheet, revision 4 (18 March 2019) | specifications (p1); frequency response and noise spectrum with their markers (p3) |"),
    ("Appendix E: results file",
     "| `data/results/benchmark_commercial.json` | the commercial current amplifiers against the leading designs (Section "
     "6.11; Tables A6.40 and A6.41), from `scripts_archive/benchmark_commercial.py`, whose `--tables` option prints the "
     "table rows and whose `--figure` option draws Figure 34 |",
     "| `data/results/benchmark_commercial.json` | the commercial current amplifiers against single-stage TIAs of the same "
     "gain (Section 6.11; Tables A6.40 and A6.41): the single-stage designs at every matched feedback resistor, the "
     "bandwidth a single stage reaches against the gain, and each comparison, from `scripts_archive/benchmark_commercial.py`, "
     "whose `--tables` option prints the table rows and whose `--figure` option draws Figure 34 |"),
]

BLOCKS = [  # (what, start marker, end marker, new text); the text from start up to end is replaced
    ("Section 6.11", "### 6.11 How the designs compare with commercial current amplifiers\n", "\n---\n\n## 7. Composite front ends", S611),
    ("Table A2.6", "*Table A2.6. ", "\n### A3. Tables of Chapter 3: TIA theory", TA26),
    ("Tables A6.40-A6.41", "*Table A6.40. ", "\n### A7. Tables of Chapter 7: Composite front ends", TA640),
    ("Appendix C item 25", "25. **The commercial current amplifiers (Sections 2.7 and 6.11).**\n", "\n\n---\n\n## Appendix D. References", C25.rstrip("\n")),
    ("Section 9.4 paragraph", "**Commercial current amplifiers take the two corners of the same trade (Section 6.11).**",
     "For dynamic range at 0.1–10 mA, then, a single op amp is the simplest answer", S94),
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
    ok = True
    for what, start, end, new in BLOCKS:
        ns, ne = text.count(start), text.count(end)
        i = text.find(start)
        j = text.find(end, i + len(start)) if i >= 0 else -1
        good = ns == 1 and ne == 1 and i >= 0 and j > i
        print(f"{'ok ' if good else 'BAD'} block {what}: start {ns}, end {ne}, {j - i if good else '-'} characters replaced")
        ok &= good
        if good:
            text = text[:i] + new + text[j:]
    for what, old, new in SECTION_EDITS:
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
    data = text.encode("utf-8")
    path.write_bytes(data)
    print(f"written; new hash {hashlib.sha256(data).hexdigest()[:12]}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
