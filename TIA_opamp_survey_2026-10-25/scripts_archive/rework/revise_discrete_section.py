"""Revise Section 7.1's construction circuits after their review: definitive wording (no "original", no
"does not establish"), declarative bring-up steps, the DC-coupled variant as Figure 36, the follower's input range
in one place, the restored bias facts (enhancement-mode parts, the bipolar design's R_D and emitter, I_B R_F), the
low-frequency loop and the DC gain step, the card checked against the datasheet's transfer curve (Eqs. (63a)-(63c)),
the distortion-limited ceiling against OPA855, and the matching changes in Chapter 7's opening, Sections 6.8, 7.3 and
9, Tables A6.35, A7.4 and A7.11, Figure 33's caption and Appendices B, C and E.  The numbers come from
scripts_archive/fet_front_end/discrete_distortion_numbers.py and the two result files of Section 7.1.

Usage: python revise_discrete_section.py NOTE EXPECTED_HASH [--dry-run]

Run after renumber_figures_from_36.py.  The note is written only if it has the given hash and every anchor occurs
exactly once; its line endings are kept.
"""
import hashlib
import sys
from pathlib import Path

SUBS = []      # (what, old, new): old occurs exactly once in the text
BLOCKS = []    # (what, start_prefix, end_prefix, new): from the line starting with start_prefix up to the next line
#                starting with end_prefix (not included)
INSERTS = []   # (what, line_prefix, new): new inserted after the unique line starting with line_prefix


def sub(what, old, new):
    SUBS.append((what, old, new))


sub("Chapter 7 opening",
    "to lower the floor, and designs and verifies such composites.",
    "to lower the floor, designs and checks such composites, and gives a construction circuit for the pHEMT "
    "composite with its parts, bring-up and distortion.")
sub("7.1: the noise-only bound",
    "These are noise-only bounds at an unchanged ceiling. The original composite calculation in Table A7.4 assumes "
    "1.5 V peak from OPA859; the follower's input common-mode limit and the transistor stage's distortion prevent "
    "treating that assumption as a usable signal ceiling. The construction circuit and its separate checks below "
    "establish the distinction.",
    "These are noise-only bounds at an unchanged ceiling. A discrete input stage does not keep that ceiling: OPA859 "
    "as a follower accepts at most +0.9 V at its input, and the transistor's second harmonic limits the construction "
    "circuit of Figure 35 at 100 MHz to 45–63 mV at −60 dBc, against OPA855's 1.52 V (Table 7.2, Eq. (63c)).")
sub("7.1: the resonant detectors",
    "Both detectors are resonant; their results do not establish the loop stability or dynamic range of the broadband "
    "cascode considered here. Resonant feedback circuits also require a stability check. The composites below apply "
    "discrete input devices to a broadband TIA with feedback through $R_F$.",
    "Both detectors are resonant, at 500 and 90 MHz. The composites below carry the idea into a broadband TIA with "
    "feedback through $R_F$, whose loop has to be stable over the whole band and at every capacitance corner "
    "(Eqs. (60)–(61)).")
sub("7.1: circuit heading",
    "**The model circuit and its construction circuit (Figure 35).**",
    "**The ideal model and the construction circuit (Figure 35).**")
sub("7.1: the two circuits",
    "Eqs. (60)–(61) and Table A7.4 describe the original model with an ideal series DC level shift and an "
    "AC-grounded source. Figure 35 instead gives a physical implementation for the 10–150 MHz band: a bypassed source "
    "resistor, a coupling capacitor and a DC return at the buffer input. Its bias, low-frequency response and "
    "simulation results are given separately below; it is not DC-coupled.",
    "Eqs. (60)–(61) and Table A7.4 describe the ideal model, with an ideal DC level shift between the drain and the "
    "buffer and Q1's source grounded. Figure 35 is the construction circuit for the band 10–150 MHz, in which a "
    "bypassed source resistor, a coupling capacitor and a DC return at the buffer's input take the place of the level "
    "shift; it is AC-coupled, and Figure 36 gives a DC-coupled variant. Their bias, low-frequency response and SPICE "
    "checks follow the noise analysis below.")
sub("7.1: the level-shift bullet",
    "- The original model's level shift is an ideal DC source and sets the drain voltage. It provides no construction "
    "method. In Figure 35, $C_A$ blocks the drain's DC voltage, $R_B$ sets the buffer input near ground and $R_{S1}$ "
    "sets Q1's current by self-bias. The input and output can therefore sit near zero without a floating 4.5-V source.",
    "- In the ideal model the level shift is an ideal DC source between the drain and the buffer, which no single part "
    "provides. In Figure 35, $C_A$ blocks the drain's DC voltage, $R_B$ holds the buffer's input at ground and "
    "$R_{S1}$ sets Q1's current by self-bias, so the summing node and the output sit near 0 V without a floating "
    "4.5-V source.")
sub("7.1: the bipolar design's values",
    "At 1 mA ($C_N$ = 4 pF, $C_F$ = 0.60 pF) it has",
    "At 1 mA ($R_D$ = 11.7 kΩ, $C_N$ = 4 pF, $C_F$ = 0.60 pF, Q1's emitter at −0.73 V) it has")
sub("7.1: the high-photocurrent paragraph",
    "Under the original assumed 1.5-V ceiling, at 1 mA",
    "With the same 1.5-V ceiling, at 1 mA")
sub("7.1: source leads and damping",
    "Both source leads (pins 1 and 3, p2) must connect to the source node shown for that transistor. In Figure 35 Q1 "
    "returns to RF ground through its source bypass, while Q2 returns to Q1's drain at $v_x$; grounding Q2's sources "
    "would destroy the cascode connection. Q2's gate is bypassed at its pin. Any additional drain damping requires "
    "another loop and noise check; it is not included in the construction results.",
    "Both source leads (pins 1 and 3, p2) of each transistor go to its own source node: Q1's to $v_s$, which reaches "
    "RF ground through $C_{S1}$ beside the pads, and Q2's to Q1's drain at $v_x$, which is the cascode connection. "
    "Q2's gate is bypassed at its pin. The construction circuit has no damping resistor in the drains; one would "
    "change the loop gain and the noise and would enter the SPICE check like every other part.")
BLOCKS.append(("Figure 35 caption", "*Figure 35. Construction circuit for a CE3512K2 cascode", "", r"""*Figure 35. The construction circuit of the pHEMT composite: a CE3512K2 cascode followed by an OPA859 follower, for the band 10–150 MHz, with the values of Table 7.1. (a) The signal path and the source bias. $R_{S1}$ self-biases Q1 at 10 mA and is selected for the part fitted; its bypass $C_{S1}$ makes the source an RF ground. Q2's gate bias is set for $v_x = v_s + 2$ V, and $R_D$ = 1.05 kΩ then puts the drain $v_d$ near 4.5 V, so that each transistor has about 2 V from drain to source. Both source pins of each transistor go to the source node drawn for it. $C_A$ and $R_B$ couple the drain to the follower and hold its input and output at 0 V. The outer feedback $R_F \parallel C_F$ returns from $v_o$ to the photodiode side of the 10-Ω gate stopper $R_g$; $C_F$ is the total across $R_F$, the resistor's own capacitance and the pads included. The 200-Ω load is that of Chapter 5, and the output is observed with a high-impedance probe. (b) The cascode-gate bias: a potentiometer filtered by 100 kΩ and bypassed at Q2's gate pin. The DC voltages are the nominal ones of the SPICE check. $C_N$ is 8.2 pF, where the ideal model of Table A7.4 has 8 pF; the bipolar design of Table A7.4 exists only in the ideal model. Amplifiers: CE3512K2 with OPA859.*
"""))
BLOCKS.append(("7.1: the dynamic-range bullet", "- **The original dynamic-range figures are upper bounds.**", "", r"""- **At an unchanged ceiling the dynamic range barely moves.** With the buffer's 1.5-V peak at 100 MHz, Table A7.4 gives 84.2, 77.5, 68.5 and 58.6 dB at 0, 0.1, 1 and 10 mA for the pHEMT composite and 83.3, 77.1, 68.2 and 58.3 dB for the bipolar composite at 1 mA, crediting their 7–10 % lower transimpedance at 100 MHz (1.80–1.85 kΩ) as Eq. (49) prescribes. With $\lvert Z_T\rvert = R_F$ the pHEMT composite gives 83.2, 76.6, 67.6 and 57.7 dB, within 0.3 dB of OPA955 from the dark to 10 mA. These figures bound what the lower floor gives at an unchanged ceiling. The construction circuit has a lower ceiling: its follower accepts at most +0.9 V at its input, and its second harmonic limits it to 45–63 mV at −60 dBc at 100 MHz (Table 7.2, Eq. (63c)).
"""))
BLOCKS.append(("7.1: the bias bullet", "- **Bias and follower common-mode range must both be checked.**", "", r"""- **The gate sits at $V_{GS}$ unless the source is lifted, and the follower limits the swing either way.** CE3512K2 is a depletion device that carries 10 mA at about −0.5 V (p4) and cuts off between −0.39 and −1.10 V (p3). With a grounded source, as in the ideal model, the bias loop through $R_F$ puts the summing node, and with it the buffer's output, at $V_{GS}$: −0.50 V in the simulation. A bypassed source resistor, as in Figure 35, lifts the source to about +0.5 V and leaves the gate and the output near 0 V; it is selected for each part, since the cutoff voltage spreads by 0.7 V between minimum and maximum (p3). Serikawa and Furusawa bias their source follower the same way, with the gate at 0 V and 47 Ω from the source setting 10 mA [A23, p. 4]. An enhancement-mode part avoids the negative gate: SAV-551+ needs +0.22 to +0.46 V for 15 mA at 3 V (p2), and ATF-54143 about +0.6 V for 60 mA (p10). Whatever the bias, OPA859 as a unity follower on ±2.5 V accepts at most +0.9 V at its input (p6), while its output reaches +1.45 V into 200 Ω (p7), so a 1.5-V peak around 0 V is not available (the follower's input range, below). The bipolar composite puts its emitter at $-V_{BE}$ for the same reason, and its base current then shifts the output by $I_BR_F$, 5–66 mV at 1–10 mA.
"""))

BLOCKS.append(("7.1: the AC construction circuit", "**Building Figure 35.**", "**DC-coupled variant: trim the offset", r"""**Building Figure 35.** Table 7.1 completes the circuit with its parts, values and connections, as starting values for a prototype with the balanced pair of Figure 1. Every ground in it is the same RF ground, and the circuit is built on a PCB with short surface-mount connections. The transistors' 10-mA bias is independent of the photocurrent $I_1+I_2$.

*Table 7.1. Parts and connections for Figure 35. Capacitances at RF nodes are totals, with the pads and traces included. Transistor pins from CEL CDS-0018-05 Issue B, p2; OPA859 pins and supply bypass from TI SBOS852A, pp. 3 and 24–25. Amplifiers: CE3512K2 with OPA859.*

| Part or connection | Value and implementation |
|---|---|
| Q1, Q2 | CE3512K2. On each device pin 4 is the gate, pin 2 the drain and pins 1 and 3 the source. Both source pins of Q1 go to $v_s$ and both of Q2 to $v_x$; neither source node is a DC ground. The footprint follows the datasheet's top view (p2). |
| $R_{S1}$, source bias | 49.9 Ω, 1 %, 0402, as the starting value; a fixed value is then selected for the Q1 fitted, to give 10 mA. Footprints for 10–110 Ω cover the adjustment for most parts, but the datasheet's limits do not bound it for every part. A leaded trimmer would add inductance in the source and is not used. |
| $C_{S1}$, source bypass | 100 nF, 25 V, X7R, in parallel with 1 nF, 25 V, C0G, from $v_s$ to ground beside Q1's two source pads, each with its own short return. Their series resistance and inductance, and the resonance between the two, enter the SPICE check with the values given below. |
| $R_D$ | 1.05 kΩ in total: 1.00 kΩ and 49.9 Ω, 1 %, in series. The 1-kΩ part dissipates 0.10 W at 10 mA and is rated for at least 0.25 W. The supply decoupling sits on the supply side of $R_D$, not across it. |
| $C_N$ | 8.2 pF, C0G, ±2 %, 0402, from $v_d$ to ground (8 pF in the ideal model of Table A7.4). |
| $C_A$, drain coupling | 10 nF, at least 25 V, C0G, 0402 or 0603, from $v_d$ to OPA859 IN+, with about 4.5 V DC across it and a short trace to IN+. |
| $R_B$, input DC return | 10.0 kΩ, 1 %, from OPA859 IN+ to ground. It holds the follower's input at 0 V at DC and loads the drain at RF; its noise and its loading are in the SPICE check. |
| $R_g$ | 10 Ω, 0402, at Q1's gate pad; the photodiodes and $R_F\parallel C_F$ connect to its other end. Its noise follows Eq. (63); no inductor is fitted across it. |
| $R_F$, $C_F$ | 2.00 kΩ, 0.1–1 %, thin film, 0402, with 0.55 pF in total across it: a 0.47-pF C0G part, ±0.05 pF, directly across $R_F$, beside the 0.08 pF that the resistor, its pads and the amplifier's pins bring (Table 1.1, Appendix G). The SPICE check covers totals of 0.45–0.65 pF, and the total is measured on the assembled board. |
| P1 and $R_{B2}$ | A 10-kΩ multiturn potentiometer across a quiet +5 V and ground, its wiper through 100 kΩ to Q2's gate, which is bypassed to ground at its pad with 100 nF, 25 V, and 100 pF, 25 V, C0G. The gate starts near 2 V and is set from the measured $v_x-v_s$, not from the wiper's position, because Q2's gate leakage drops a DC voltage across the 100 kΩ. |
| OPA859, WSON-8 DSG | IN+ (pin 4) to $C_A$ and $R_B$; IN− (pin 3) directly to FB (pin 1) for the local unity feedback; OUT (pin 6) to $v_o$, the outer feedback and the load. VS+ (pin 7) and PD (pin 8) to +2.5 V; VS− (pin 5) and the exposed thermal pad to −2.5 V, since the pad belongs to VS− (p3) and is not grounded on split supplies; NC (pin 2) open. |
| Supply bypass | At OPA859, 100 nF and 100 pF from each supply pin to ground with short returns, and 4.7 µF per rail farther away (pp. 24–25). The +15-V supply is bypassed with 100 nF and 4.7 µF on $R_D$'s supply side. The prototype runs from regulated bench supplies; the SPICE check uses ideal rails. |
| Photodiodes and bias | The balanced pair of Figure 1, 1 pF in total at its reverse bias, from separate filtered positive and negative bias rails within the diodes' ratings, for example ±5 V. Each bias node has one low-inductance 10-nF bypass and a 100-Ω feed resistor that also monitors the diode's current (Section 8.9 (e)). The diodes' bandwidth, capacitance, optical power handling and linear current range come from their own datasheet. |
| Output load and measurement | 200 Ω to ground, observed with a low-capacitance active high-impedance probe. A 50-Ω instrument connected directly would change the load from the 200 Ω of the SPICE check, and a 49.9-Ω series resistor into 50 Ω presents about 100 Ω and halves the delivered voltage: another load, outside the check. |

The DC design follows from the node voltages. With balanced light and small gate leakage, $v_g\simeq v_o\simeq0$. Q1 needs about $V_{GS1}=-0.5$ V at 10 mA, so $v_s\simeq0.5$ V and $R_{S1}\simeq0.5/0.010=50$ Ω. With $v_x=v_s+2\ \mathrm V\simeq2.5$ V and a similar Q2, $V_{B2}=v_x+V_{GS2}\simeq2.0$ V. Finally $v_d=v_x+2\ \mathrm V\simeq4.5$ V gives $R_D=(15-4.5)/0.010=1.05$ kΩ. The measured source voltage and each part's $V_{GS}$ take precedence over these nominal values. Each transistor dissipates about 20 mW.

At RF, $C_A$ carries the drain signal while $R_B$ supplies the DC return. With the buffer's small input current neglected, a drain driving resistance $R_o$ and $s=j2\pi f$, the series capacitor and $R_B$ give

$$
\frac{v_{\mathrm{bi}}}{v_{d,\mathrm{oc}}}
=\frac{R_B}{R_o+1/(sC_A)+R_B}
=\frac{R_B}{R_o+R_B}\,
\frac{sC_A(R_o+R_B)}{1+sC_A(R_o+R_B)},
$$

where $v_{d,\mathrm{oc}}$ is the open-circuit drain signal. The coupling network's pole thus lies at $1/[2\pi C_A(R_o+R_B)]$ = 1.44 kHz for $R_o\simeq R_D$ = 1.05 kΩ. It lies inside the feedback loop and sets the circuit's low-frequency edge: the loop gain falls through unity near the closed-loop lower −3-dB point, 106 Hz in SPICE, where the coupling network leads by $\arctan(1.44\ \mathrm{kHz}/106\ \mathrm{Hz})$ = 85.8° and leaves 94° of phase margin; the source bypass, whose zero lies at $1/(2\pi R_{S1}C_{S1})$ = 31.6 kHz, adds 0.15°. Below 106 Hz the response falls as one pole, and the circuit has no DC transimpedance, so it is not for DC measurements. $R_B$ loads the drain by $R_o\parallel R_B$ and adds noise, both included in the SPICE check below.

**The construction circuit in SPICE.** `scripts_archive/discrete_build_check.py` writes the decks to `spice/runs/discrete_build/` and the results to `spice/results/discrete_build.json`. It uses the CE3512K2 card of Table A7.10, TI's OPA859 macromodel and 1 µA of gate leakage for Q1. Each source-bypass capacitor has 0.15 nH of series inductance, with 0.03 Ω for the 100 nF and 0.05 Ω for the 1 nF, and $C_A$ has 0.3 nH and 0.1 Ω: lumped estimates for the parts, not values extracted from a layout. The cascode-gate bypass and the supplies are ideal apart from the drawn resistors, and Q2's gate leakage, which the bias adjustment absorbs, has no noise source in the decks. Every deck finds its operating point only with gmin stepping.

- At the nominal operating point the transistors carry 9.99 mA, with $v_s=0.498$ V, $v_x=2.501$ V, $v_d=4.512$ V and $v_o=0.076$ mV; the assumed gate leakage puts the summing node at −1.92 mV.
- At nominal capacitances the transimpedance is 1.966 kΩ on the 1-MHz plateau and 1.799 kΩ at 100 MHz, the upper −3-dB bandwidth 200.7 MHz, the phase margin 57.0° and the gain margin 13.5 dB.
- Over the 27 combinations of $C_D=0.8,1.0,1.2$ pF, total $C_F=0.45,0.55,0.65$ pF and $C_N=8.2$ pF ±2 %, the bandwidth is at least 152.0 MHz, the phase margin at least 50.0°, the gain margin at least 11.6 dB and the peaking at most 0.044 dB above the 1-MHz plateau. The loop gain, scanned from 0.01 Hz to 10 GHz, falls through unity once in every case. The transistors' own stability at microwave frequencies depends on the layout, which the lumped decks do not contain (bias, package and layout, above).
- The input-referred noise is 3.05 pA/√Hz at 100 MHz and 35.9 nA rms over 10–150 MHz. The band starts at 10 MHz, above the circuit's low-frequency edge, so the figure is not the 0–150 MHz band noise of Table A7.4. The gate leakage and the noise at baseband are the assumed ones of this section (Appendix C).
- The 27 combinations include $C_N$'s tolerance, which the nine corners of the ideal model in Table A7.4 leave out. Device spread, temperature, supply noise, probe capacitance and an extracted layout lie outside the check; at the slowest corner the bandwidth exceeds 150 MHz by only 2.0 MHz, which the board has to confirm.

**The follower's input range limits the swing.** On ±2.5 V, OPA859's input common-mode range reaches +0.9 V at minimum and +1.1 V typically, from its limits of 3.4 V minimum and 3.6 V typical on 0–5 V with a CMRR above 66 dB (p6). A unity follower's input follows its output, so around 0 V a positive peak above 0.9 V leaves that range, although the output stage reaches +1.45 V into 200 Ω (p7). The construction circuit therefore takes 0.8 V as its largest peak for headroom; at that amplitude Q2's drain–source voltage swings between 1.26 and 2.79 V, inside the recommended 1–3 V. Returning $R_B$ to about −0.2 V instead of ground would centre the follower in the overlap of its guaranteed input and output ranges, −1.35 to +0.9 V (pp. 6–7), and allow ±1.1 V, 1.9 dB more; that helps only at tones below about 21–25 MHz, where the second harmonic (Eq. (63c)) stays under −60 dBc at 0.9 V.

*Table 7.2. Sine checks of Figure 35 at nominal capacitances, with the CE3512K2 card of Table A7.10 and TI's OPA859 macromodel. The current amplitude is set from the small-signal transimpedance for the output peak listed, and the harmonics are fitted over the last 16 of 48 periods. The second harmonic comes from the card's square-law transfer characteristic, which at 10 mA overstates that of the datasheet's typical curve by 2.9 dB (Eqs. (63a)–(63b)); OPA859's own, −60 dBc at 1 V peak and 100 MHz in its datasheet (p6), lies 27 dB below the table at 100 MHz. Amplifiers: CE3512K2 with OPA859.*

| Requested output peak | HD2 at 100 / 150 MHz (dBc) | HD3 at 100 / 150 MHz (dBc) |
|---|---|---|
| 20 mV | −67.1 / −60.3 | −116.6 / −108.1 |
| 100 mV | −53.1 / −46.4 | −88.7 / −80.1 |
| 800 mV | −34.6 / −27.6 | −52.0 / −43.3 |

**The second harmonic sets the ceiling at high frequencies.** The 800-mV cases deliver 0.800 and 0.798 V and stay inside the follower's input range and the transistors' recommended drain–source range, yet carry −34.6 and −27.6 dBc of second harmonic. Around its operating point the drain current of a FET is $i_d=g_mv_{gs}+\tfrac12g_m'v_{gs}^2+\tfrac16g_m''v_{gs}^3$, with $g_m'=\mathrm dg_m/\mathrm dV_{GS}$. In the composite the second-order current is injected at the drain, inside the loop, while the gate carries the error voltage $v_o/A$, with $A=g_mZ_dB$ the gain from gate to output, $Z_d$ the impedance at the drain and $B$ the buffer's gain. Relative to the fundamental, the output's second harmonic is then

$$
\mathrm{HD2}\simeq\frac{g_m'}{4g_m^2}\,
\frac{V_o\,\lvert Z_d(2f)\rvert}{\lvert B\rvert\,\lvert Z_d(f)\rvert^2\,\lvert1+T(2f)\rvert},
\tag{63a}
$$

where $V_o$ is the output peak and $T$ the loop gain. It grows in proportion to the amplitude and, since $C_N$ makes $Z_d$ fall as $1/f$ while the loop gain falls with frequency, nearly as $f^2$: from 20 to 100 mV Table 7.2 rises by 13.98 dB, which is $20\log_{10}5$, and from 100 to 150 MHz by 6.73 dB, an exponent of $6.73/(20\log_{10}1.5)$ = 1.91. At 100 MHz and 0.8 V the gate swings by $V_o/A$ = 0.8 V/12.4 = 64 mV, with $A=g_m/2\pi f(C_N+C_d)$ = 69 mS/[2π × 100 MHz × (8.2 + 0.65) pF].

The card is a square law, $I_D=\beta(1+\lambda V_{DS})(V_{GS}-V_{TO})^2$ with the values of Table A7.10, so that at 10 mA and $V_{DS}$ = 2 V

$$
\frac{g_m'}{g_m}=\frac{1}{V_{GS}-V_{TO}}=\frac{1}{-0.500\ \mathrm V+0.79\ \mathrm V}=3.45\ \mathrm{V^{-1}},
\qquad
g_m=69.0\ \mathrm{mS}.
\tag{63b}
$$

The datasheet's typical transfer curve at $V_{DS}$ = 2 V (p4), digitized and fitted over ±0.2 V around 10 mA with a cubic $a_0+a_1\delta+a_2\delta^2+a_3\delta^3$ in $\delta=V_{GS}+0.494$ V, passes 10 mA at −0.494 V with $g_m=a_1$ = 61.7 mS, $g_m'/g_m=2a_2/a_1$ = 2.38 V⁻¹ and $a_3/a_1$ = −1.14 V⁻². By Eq. (63a) the second harmonic scales as $g_m'/g_m^2$, which is 0.238/0.069² = 50.0 Ω/V for the card and 0.147/0.0617² = 38.6 Ω/V for the curve, 2.26 dB apart. The curve's lower $g_m$ also lowers the loop gain at 200 MHz from 1.62 to 1.45, which adds 0.6–0.7 dB, so the card overstates the second harmonic of a typical part by 2.9 dB. The curve's third-order term, which the card lacks, gives a direct HD3 of $\lvert a_3\rvert v_{gs}^2/4a_1$ = 1.14 V⁻² × (64 mV)²/4, −58.5 dBc before the loop at 0.8 V and 100 MHz, below the −52.0 dBc that the loop makes from the second-order term, so the HD3 column holds as well.

With a second-harmonic limit of −60 dBc, the ceiling follows from the 20-mV row of Table 7.2:

$$
V_{\mathrm{pk},-60}=20\ \mathrm{mV}\times10^{(-60\ \mathrm{dB}-\mathrm{HD2}_{20\,\mathrm{mV}})/20\ \mathrm{dB}},
\tag{63c}
$$

which gives $20\ \mathrm{mV}\times10^{7.07/20}$ = 45.1 mV at 100 MHz and $20\ \mathrm{mV}\times10^{0.34/20}$ = 20.8 mV at 150 MHz with the card, and 63.0 and 29.0 mV with the 2.9-dB lower second harmonic of the typical curve. OPA855 meets the same limit up to its swing: its datasheet gives −65 dBc HD2 at 1 V peak and 100 MHz into 200 Ω at a gain of 7 (Table A6.31), its TIA has more loop gain at 100 MHz than that test (Section 6.4.4), and at its 1.52-V ceiling the scaled figure is $-65+20\log_{10}1.52$ = −61.4 dBc. With 36.5 nA of band noise (Table A7.4) and a transimpedance of 1.799 kΩ at 100 MHz, Eq. (50) gives the construction circuit 53.7, 47.1, 38.0 and 28.2 dB at 0, 0.1, 1 and 10 mA with the card's ceiling, and 56.6, 50.0, 40.9 and 31.0 dB with the typical curve's, against 80.8, 76.0, 67.6 and 57.8 dB for OPA855 (Table A6.33): 24–30 dB less at a 100-MHz tone, at every photocurrent. The ceiling grows towards lower tones as $f^{-1.91}$, so the −60-dBc amplitude reaches the follower's 0.9 V at $100\ \mathrm{MHz}\times(45.1\ \mathrm{mV}/0.9\ \mathrm V)^{1/1.91}$ = 20.9 MHz, or 24.9 MHz with the typical curve. Below those tones the follower's input range sets the ceiling, 4.6 dB below OPA855's 1.52 V.

**Balance, adjustment and first measurements.** At DC, $C_A$ is open and the follower holds $v_o$ near zero whatever the drain does. With positive $\Delta I$ defined as current into the summing node and the gate leakage $I_G$ drawn from it, Kirchhoff's current law gives $\Delta I-I_G+(v_o-v_g)/R_F=0$, hence $v_g=v_o+R_F(\Delta I-I_G)$. A 10-µA imbalance therefore moves $v_g$ by 20 mV, which changes Q1's current and the drain bias although $v_o$ stays near zero: SPICE gives 9.69 and 10.28 mA and $v_d$ = 4.82 and 4.20 V for −10 and +10 µA. The optical balance is therefore trimmed to within ±10 µA, from the two DC current-monitor resistors and from $v_g$ against its dark value; the sum of the diode currents still sets the shot noise. The output-sensing servo of Section 8.9 (d) cannot see this imbalance through the AC-coupled drain, so an automatic balance senses the summing node or the diode currents instead, with its own loop and noise analysis. The prototype is brought up in five steps.

1. With the light blocked and the photodiode bias off, the footprint, the WSON thermal-pad connection and the polarity of every rail are checked. The ±2.5-V buffer supplies and the filtered gate bias, with P1 near its nominal 2 V, come up before the drain supply. The 100-kΩ feed limits the current that the gate bias can drive into Q2, but it does not protect against an arbitrary power sequence.
2. The drain supply rises slowly from zero, with a 12-mA current limit, while $v_s$, $v_x$ and $v_d$ are watched. The source resistor is selected for 10 mA and P1 set for $v_x-v_s=2$ V, and $v_d-v_x\simeq2$ V is checked at the final +15 V. The ramp pauses for a bias correction whenever a $V_{DS}$ approaches 3 V: CEL recommends 1–3 V and rates 4 V as the absolute maximum (p2), and the 15 V is a supply behind $R_D$, never a voltage across a transistor. The prototype has no automatic start-up, brownout or hot-plug protection, and this supervised ramp takes its place.
3. The gate current is measured from the DC current balance in the dark and followed over temperature. Then the photodiode bias and the light come up gradually, the optical split is trimmed, and the three transistor voltages are checked again. The optical power and each diode's current stay within that diode's linear range, which its own datasheet gives; a small capacitance does not imply that a diode carries 10 mA linearly.
4. RF tests start at about 20 mV output peak into the intended load: the transimpedance, the peaking, the noise with the light blocked and its scaling with $I_1+I_2$, and then the amplitude, swept against the application's harmonic limit (Eq. (63c)). DC probes come off the summing node and the cascode nodes for RF measurements, since their capacitance can exceed the node's own.
5. Microwave oscillation and bias shifts are looked for over the intended temperature and illumination range; the 10-Ω gate stopper and the short bypass paths are the first measures against an oscillation. To shut down, the drain supply ramps down before the gate bias and the buffer supplies go off.

Figure 35 with Table 7.1 is thus a complete prototype for 10–150 MHz. Its lower floor gains 2.7 dB over OPA855 in the dark and 0.73 dB at 0.1 mA, within the bound of Table A7.1. Its ceiling is lower at every tone, 0.9 V from the follower below about 21–25 MHz and the second harmonic above, so that under a −60-dBc limit it has 24–30 dB less dynamic range than OPA855 at a 100-MHz tone and does not replace the single-stage designs of Chapter 6.

"""))

BLOCKS.append(("7.1: the DC-coupled variant", "**DC-coupled variant: trim the offset", "### 7.2 A high-voltage output stage", r"""**A DC-coupled variant with the offset trimmed through the inverting input (Figure 36).** A trimmer can set the operating point while the circuit keeps its DC transimpedance, provided it feeds OPA859's inverting input through a resistor and the op amp keeps local negative feedback: a potentiometer tied directly to the inverting input of a follower would load the output, and without the feedback the op amp would run open loop. The drain's 4.5 V also lies far above the +0.9 V that OPA859 on ±2.5 V accepts at IN+ (p6), whatever the voltage at IN−. Figure 36 therefore combines the inverting-input trim with a resistive divider that translates the drain's DC level, and keeps the transistors, their source bias and the outer $R_F\parallel C_F$ of Figure 35.

![Figure 36](figures/fig21b_discrete_dc.png)

*Figure 36. The DC-coupled variant of Figure 35: the buffer and the offset adjustment. This network replaces Figure 35's coupling capacitor $C_A$, its input return $R_B$ and the follower's feedback short; $R_D$ becomes 750 Ω and $C_N$ 12 pF, and Q1, Q2, $R_g$, the outer $R_F\parallel C_F$, the supply bypass and the transistor bias stay as in Figure 35 and Table 7.1 (changes in Table 7.3). The divider $R_T$, $R_B'$ runs continuously from the drain to a quiet −12-V reference $V_R$ and puts IN+ near 0.32 V; $C_T'$ and $C_B'$ lie across its resistors and compensate it, as parallel paths, not DC-blocking capacitors, $C_B'$ being the added capacitance without the amplifier's own. $R_{F2}$ and $R_{G2}$ give a non-inverting gain of 4/3, which undoes the divider's 3/4. P2's bypassed wiper drives the far end of $R_{G2}$, so the adjustment enters IN− through 300 Ω. The outer feedback returns from $v_o$ to the photodiode summing node, as in Figure 35. The DC voltages are the nominal ones of the SPICE check. Amplifiers: CE3512K2 with OPA859.*

**How the trim sets the offset.** At DC, with the input currents neglected, Kirchhoff's current law at IN+ gives

$$
\frac{v_+-v_d}{R_T}+\frac{v_+-V_R}{R_B'}=0,
\qquad
v_+=\frac{R_B'v_d+R_TV_R}{R_T+R_B'}
=\frac34v_d+\frac14V_R,
$$

where $R_T=1$ kΩ, $R_B'=3$ kΩ and $V_R=-12$ V. The current law at IN− is

$$
\frac{v_--v_o}{R_{F2}}+\frac{v_--V_T}{R_{G2}}=0.
$$

For a locally closed loop with $v_-\simeq v_+$, $R_{F2}=100$ Ω and $R_{G2}=300$ Ω, this becomes

$$
v_o=\left(1+\frac{R_{F2}}{R_{G2}}\right)v_+
-\frac{R_{F2}}{R_{G2}}V_T
=\frac43v_+-\frac13V_T
=v_d+\frac{V_R-V_T}{3}.
$$

Thus $v_d=4.5$ V and $V_T=1.5$ V would give $v_o=0$ with both op-amp inputs near 0.375 V. In SPICE, with P2 set for zero output, the circuit settles at $v_d=4.430$ V and $V_T=1.290$ V, with both inputs near 0.323 V. The resistor network translates the DC level, and the trimmer selects the remaining offset. Raising $V_T$ lowers $v_o$ at a fixed $v_d$, but the outer transistor loop responds as well, so the adjustment is part of the composite's bias, not a subtraction after the TIA.

The potentiometer's own resistance enters too. A 100-Ω potentiometer across ground and +2.5 V, with its wiper at the fraction $p$ from the grounded end, has an unloaded voltage $V_w=2.5p$ and a Thévenin resistance $R_w=100p(1-p)$ Ω. At DC its wiper is loaded by $R_{G2}$, which gives

$$
V_T=\frac{R_{G2}V_w+R_wv_-}{R_{G2}+R_w},
\qquad
v_o\simeq\left(1+\frac{R_{F2}}{R_{G2}+R_w}\right)v_+
-\frac{R_{F2}}{R_{G2}+R_w}V_w.
$$

The model needs $p=0.5481$, not $1.290/2.5$, because the wiper supplies about 3.23 mA to $R_{G2}$. P2 dissipates about 62.5 mW before that load and is a multiturn part rated for at least 0.25 W. Its bypass makes the wiper an RF ground and restores the local RF gain of 4/3. P2 and its wiring stay away from IN−, while $R_{F2}$, $R_{G2}$ and the wiper bypass sit beside the amplifier.

**The common-mode range of the DC variant.** At the nominal operating point both inputs sit near $V_{\mathrm{CM}}=(v_++v_-)/2\simeq0.323$ V, 0.58 V below OPA859's +0.9-V limit on ±2.5 V. With the trim node bypassed, IN+ carries three quarters of the output signal, so the limit allows an output peak of

$$
V_{o,\mathrm{pk}}<\tfrac43\,(0.9\ \mathrm V-v_{+,\mathrm{DC}})=\tfrac43\,(0.9-0.323)\ \mathrm V=0.77\ \mathrm V.
$$

In the 500-mV sine checks below, IN+ stays between −0.05 and +0.71 V, 0.19 V inside the limit. Other trim settings, a DC imbalance or bias drift move $v_{+,\mathrm{DC}}$ and with it this margin, so both inputs are checked again after the final trim. As in Figure 35, the second harmonic, not this range, limits the amplitude at 100 MHz.

**Compensating the divider, and its DC load.** A bare kilohm divider would form an input pole with OPA859's capacitance. To first order its two impedances are $Z_T'=R_T/(1+sR_TC_T')$ and $Z_B'=R_B'/[1+sR_B'(C_B'+C_{\mathrm{CM}})]$, and their ratio stays constant when their time constants match:

$$
R_TC_T'\simeq R_B'(C_B'+C_{\mathrm{CM}}).
$$

The starting values give $1\ \mathrm{k\Omega}\times2.4\ \mathrm{pF}=2.40$ ns and $3\ \mathrm{k\Omega}\times(0.20+0.62)\ \mathrm{pF}=2.46$ ns, where $C_B'$ is the added capacitance, its pads included, without the amplifier's own 0.62 pF (p6). The differential input capacitance and the finite local loop gain make this a first-order rule; the SPICE checks below use the full macromodel and cover capacitor mismatches. The DC resistor ratio alone does not compensate the divider.

The divider draws $(v_d-V_R)/(R_T+R_B')\simeq(4.5+12)/4000=4.125$ mA from the drain, so $R_D$ carries about 14.1 mA, not the transistors' 10 mA alone. The nominal design gives $R_D=\frac{(15-4.5)\,\mathrm V}{(10+4.125)\,\mathrm{mA}}=743\ \Omega$; 750 Ω is the nearest standard value, and the trim absorbs the difference. It dissipates about 0.15 W. The AC variant's 1.05 kΩ would drop another 4.3 V with the divider's current and leave the drain near 0.2 V.

*Table 7.3. The DC-coupled variant of Figure 36: changes from Table 7.1. Every connection not listed stays as in Table 7.1, including both transistor source connections, the 200-Ω load, the 10-Ω gate stopper and the outer 2-kΩ/0.55-pF feedback. Amplifiers: CE3512K2 with OPA859.*

| Part or connection | DC variant |
|---|---|
| Removed | $C_A$, the 10-kΩ $R_B$ to ground, and the direct short between OPA859's FB (pin 1) and IN− (pin 3). |
| $R_D$, $C_N$ | 750 Ω, 1 %, at least 0.5 W; 12 pF, C0G, ±2 %. The larger resistor's pads add to the drain node's capacitance. |
| $R_T$, $R_B'$ | 1.00 kΩ from $v_d$ to IN+ and 3.00 kΩ from IN+ to $V_R=-12$ V; 0.1–1 %, thin film. $R_T$ is an 0402, $R_B'$ an 0603 rated for at least 0.125 W, as it dissipates about 51 mW. Their ratio sets the DC common-mode level. |
| $C_T'$, $C_B'$ | 2.4 pF across $R_T$, C0G, ±0.1 pF; 0.20 pF added in total from IN+ to $V_R$, pads included, with 0.10–0.30 pF in the SPICE check; both rated for at least 25 V. The fitted shunt capacitor is what remains of the 0.20 pF after the pad capacitance. |
| Local feedback | FB (pin 1) through $R_{F2}=100$ Ω to IN− (pin 3), and IN− through $R_{G2}=300$ Ω to $V_T$, both short 0402 parts; OUT (pin 6) remains $v_o$. |
| P2 | 100-Ω multiturn, at least 0.25 W, across ground and +2.5 V, its wiper directly at the far end of $R_{G2}$, which is bypassed to ground with 100 nF and 100 pF in parallel. A series filter resistor would drop a DC voltage that shifts the offset and the trim range, so there is none. |
| $V_R$ | A separate quiet, regulated −12-V rail carrying about 4.1 mA from the divider, bypassed near the bottom of $R_B'$ with 100 nF and local bulk capacitance. Its noise reaches IN+ through the divider; the SPICE check uses an ideal rail. |
| Supplies and first power-up | OPA859 stays at ±2.5 V. The drain supply carries about 14.1 mA, so its current limit for the first power-up is 16 mA instead of 12 mA, and the −12-V reference comes up together with it (below). |

**The DC variant in SPICE.** `scripts_archive/discrete_dc_check.py` sets P2 with the full DC loop and then checks 59 capacitance cases without setting it again: the 27 combinations of $C_D=0.8,1.0,1.2$ pF, total $C_F=0.45,0.55,0.65$ pF and $C_N=12$ pF ±2 % with the nominal divider compensation, and all 32 extreme combinations of those three and of $C_T'=2.3/2.5$ pF and added $C_B'=0.10/0.30$ pF. The results are in `spice/results/discrete_dc.json`, with the decks and logs in `spice/runs/discrete_dc/`. The transistor card, the ideal supply and reference rails and the lumped source bypass are those of the AC variant, and the trim and divider capacitors are ideal apart from the mismatches listed; resistor tolerances, package parasitics, reference noise and temperature lie outside the check. Every deck finds its operating point only with gmin stepping.

- The transistors carry 9.99 mA, with $v_s=0.498$ V, $v_x=2.498$ V, $v_d=4.430$ V and $v_o$ trimmed to zero. The +15-V supply delivers 14.09 mA, 4.11 mA of it through the divider.
- The transimpedance stays finite down to DC: 1.803 kΩ at 0.01 Hz, 1.950 kΩ at 1 MHz and 1.854 kΩ at 100 MHz. The step between DC and 1 MHz lies between the source-bypass zero at 31.6 kHz and its pole at $(1+g_mR_{S1})\times31.6$ kHz = 140 kHz. Above them the loop gain is $g_m(R_D\parallel4\ \mathrm{k\Omega})$ = 69 mS × 632 Ω = 43.6; below them the degeneration divides it by $1+g_mR_{S1}$ = 4.44, and the loaded wiper lowers the product of the local gain and the divider at DC from 1 to $\tfrac34[1+R_{F2}/(R_{G2}+R_w)]$ = 0.981, so that the loop gain at DC is 9.62. $R_FT/(1+T)$ then gives 1.81 kΩ at DC and 1.96 kΩ above the step, against 1.803 and 1.950 kΩ in SPICE. The gain is therefore calibrated at the frequency of the measurement.
- The nominal upper −3-dB bandwidth is 199.2 MHz, the phase margin 54.1° and the gain margin 12.7 dB. Over the 59 cases the bandwidth is at least 157.3 MHz, the phase margin at least 48.7°, the gain margin at least 10.5 dB and the peaking at most 0.612 dB above the 1-MHz plateau, and the loop gain, scanned from 0.01 Hz to 10 GHz, falls through unity once in every case.
- The noise is 3.17 pA/√Hz at 100 MHz and 37.3 nA rms over 10–150 MHz, the divider's resistors included, 0.33 dB above that of Figure 35 over the same band.
- With P2 fixed after the dark adjustment, DC imbalances of ±10 µA move the output by ∓18.03 mV and ±100 µA by ∓180.3 mV. The DC variant thus provides the DC error signal that the output-sensing servo of Section 8.9 (d) needs. The trim does not remove an imbalance: P2 nulls the output offset only by moving the transistors' bias, so an imbalance is removed optically or by such a servo, which needs its own loop and noise analysis.
- P2 positions of 5–95 % give dark outputs from +37.6 to −34.0 mV, with $v_d$ moving from 4.08 to 4.75 V, since the outer loop suppresses the output's response to the trim. P2 is a fine adjustment of the operating point after $R_{S1}$ is selected and the cascode gate bias set; it does not set the transistors' current.

Six sine checks at 100 and 150 MHz give HD2 of −61.1/−55.6, −47.1/−41.7 and −32.9/−27.3 dBc for output peaks of 20, 100 and 500 mV (100/150 MHz). At 500 mV the fundamental peaks are 0.500 and 0.497 V, and Q2's drain–source voltage stays between 1.47 and 2.42 V. The second harmonic lies 6.0 and 4.7 dB above that of Figure 35 at 100 and 150 MHz, mostly because the larger $C_N$ lowers both the gain from gate to drain at the signal frequency and the loop gain at its harmonic (Eq. (63a)). By Eq. (63c) a −60-dBc limit holds the DC variant to 22.6 mV at 100 MHz and 12.1 mV at 150 MHz with the card, so its ceiling, too, is set by the second harmonic.

**Bringing up the DC variant.** The optical limits and microwave checks are those of Figure 35, and the bench procedure differs in its supply sequence. With the positive drain supply off, the −12-V reference would pull the drain negative through the divider, so it never comes up alone at full voltage on an unpowered cascode.

1. For the first bias adjustment the outer $R_F\parallel C_F$ is disconnected at its output end, the summing node is held at ground and the light is blocked, so that a saturated op-amp output cannot drive Q1's gate during the supply ramp. The local $R_{F2}$/$R_{G2}$ feedback stays connected.
2. OPA859's ±2.5-V rails come up first, with P1 at zero gate bias. The positive drain supply and $V_R$ then rise together from zero in the ratio $V_R=-0.8V_{DD}$ towards +15 and −12 V, from tracking supplies or in coordinated, monitored steps, while Q2's gate bias rises gradually towards 2 V and never runs ahead of the drain ramp. Both transistors' $V_{DS}$ and IN+ are watched throughout, so that no transistor voltage reverses or exceeds a limit and both settle inside the recommended 1–3 V; the ramp pauses for a bias correction before any limit is reached. The 16-mA limit of the drain supply covers the transistor and divider currents. This is a supervised bench procedure; an automatic start-up circuit is not part of the design.
3. At the final supplies $R_{S1}$ is selected for about 10 mA through the transistors, P1 is set for $v_x-v_s$ near 2 V, and $v_d-v_x$ is checked near 2 V. The +15-V supply current includes the divider's $(v_d-V_R)/(4\ \mathrm{k\Omega})$, which is subtracted to give the transistor current.
4. P2 is set for $v_o$ near zero, the outer feedback reconnected and the summing node released from ground, and the bias and output are checked again; a few rounds between $R_{S1}$, P1 and P2 are normal. $V_T$ is measured under load, not set from the potentiometer's unloaded ratio. P2 is set in the dark, after the bias and the optical balance, never to hide a large imbalance under light.
5. RF measurements start at small amplitude into the 200-Ω load and include the divider compensation and the full loop on the board. To shut down, the light is blocked, the outer feedback isolated and the summing node grounded as during bring-up, and $V_{DD}$ and $V_R$ then ramp down together before the gate bias and the buffer supplies go off. An unattended instrument needs a sequencing and protection circuit, which is not part of this design.

"""))

INSERTS.append(("7.3: the construction-circuit decks", "Every log is scanned for the messages that mark a convergence aid",
                "\nThe construction circuits of Section 7.1 have scripts of their own. `scripts_archive/discrete_build_check.py` "
                "writes the 51 decks of Figure 35 under `spice/runs/discrete_build/` and `scripts_archive/discrete_dc_check.py` "
                "the 92 decks of Figure 36 under `spice/runs/discrete_dc/`, each with its log, and their results go to "
                "`spice/results/discrete_build.json` and `discrete_dc.json`. Every one of these decks finds its operating point "
                "only with gmin stepping, which the result files record by deck; Table A7.11 covers the decks of "
                "`spice_composite_checks.py`.\n"))
sub("Table A7.11 caption",
    "in the 406 decks of Sections 7.1–7.3, counted from their logs.",
    "in the 406 decks of `spice_composite_checks.py` (Sections 7.1–7.3), counted from their logs; the 143 decks of "
    "the construction circuits of Section 7.1 all needed gmin stepping (Section 7.3).")
sub("Section 9.4: the composites' ceiling",
    "approach OPA955's noise floor. Their usable dynamic range also depends on the follower's input common-mode range "
    "and the transistor stage's distortion; the construction and sine checks of Section 7.1 do not establish a "
    "dynamic-range advantage.",
    "approach OPA955's noise floor. Their ceiling is lower: OPA859 as a follower accepts at most +0.9 V at its input, "
    "and the transistor's second harmonic holds the pHEMT construction circuit to 45–63 mV at −60 dBc at 100 MHz, so "
    "that under that limit it has 24–30 dB less dynamic range than OPA855 at a 100-MHz tone (Section 7.1, Table 7.2).")
sub("Section 9: the pHEMT composite's P_eq",
    "−23.6 dBm for the pHEMT composite",
    "−23.6 dBm for the pHEMT composite at its ideal model's 1.5-V ceiling")
sub("Table A7.4 caption",
    "noise-only upper bounds on dynamic range at a 100-MHz tone by Eq. (50) with an assumed 1.5-V peak, and with "
    "$\\lvert Z_T\\rvert$ = $R_F$. These are results for the original ideal level-shift model, not Figure 35's "
    "construction circuit. The 1.5-V assumption omits the follower input common-mode limit and transistor distortion; "
    "it is not a usable hardware ceiling (Section 7.1).",
    "dynamic range at a 100-MHz tone by Eq. (50) with the buffer's 1.5-V peak, and with $\\lvert Z_T\\rvert$ = $R_F$, "
    "as bounds on what the lower floor gives at an unchanged ceiling. Every row is the ideal model of Eqs. (60)–(61), "
    "with an ideal level shift and a grounded source; the construction circuit of Figure 35 is limited to +0.9 V by "
    "its follower's input range and to 45–63 mV at −60 dBc at 100 MHz by its second harmonic (Section 7.1, Table 7.2).")
sub("Section 6.8: where the ceilings come from",
    "their band noise and their ceiling at a 100-MHz tone come from those tables.",
    "their band noise and their ceiling at a 100-MHz tone come from those tables, the pHEMT composite's from the ideal "
    "model of Table A7.4, whose 1.5-V ceiling its construction circuit does not reach (Section 7.1).")
sub("Section 6.8: the best usable dynamic range",
    "against 47.8, 66.0 and 71.6 dB for the chain that compresses at −10 dBm.",
    "against 47.8, 66.0 and 71.6 dB for the chain that compresses at −10 dBm. The pHEMT composite's 59.1 dB rests on "
    "the ideal model's ceiling; its construction circuit, held by its second harmonic to 45–63 mV at −60 dBc at "
    "100 MHz, clips above 25–35 µA and reaches 47.1–50.0 dB at 0.1 mA (Section 7.1), so that OPA955's 59.0 dB is the "
    "best at 0.1 mA.")
sub("Figure 33 caption",
    "the pHEMT composite of Section 7.1, a cascoded CE3512K2 at the summing node followed by an OPA859 buffer "
    "(Table A7.4); and the high-voltage composite",
    "the pHEMT composite of Section 7.1, a cascoded CE3512K2 at the summing node followed by an OPA859 buffer, at the "
    "1.5-V ceiling of its ideal model (Table A7.4); and the high-voltage composite")
sub("Table A6.35 caption",
    "the pHEMT composite of Section 7.1 (CE3512K2, Table A7.4);",
    "the pHEMT composite of Section 7.1 at the 1.5-V ceiling of its ideal model (CE3512K2, Table A7.4);")
sub("Appendix B: the construction-circuit scripts",
    "with the OPA859, THS3491 and BFP740ESD models of Table A7.10 under `spice/models/`.",
    "with the OPA859, THS3491 and BFP740ESD models of Table A7.10 under `spice/models/`, and the construction circuits "
    "of Section 7.1 from `scripts_archive/discrete_build_check.py` and `discrete_dc_check.py`.")
INSERTS.append(("Appendix C item 20: open items of the construction circuits", "    - Which ADCs reach the −152.5 to −163.6 dBFS/Hz",
                "    - The CE3512K2 card is a square law fitted at one operating point. Against the datasheet's typical "
                "transfer curve at 2 V it overstates the second harmonic by 2.9 dB at 10 mA (Section 7.1), but that curve is "
                "a DC curve of a typical part; the second harmonic of a fitted part at 100 MHz, with its traps and its spread, "
                "is not known until measured.\n"
                "    - The construction circuits' SPICE checks use ideal supply and reference rails, lumped estimates for the "
                "bypass capacitors' parasitics instead of an extracted layout, and no noise source for Q2's gate leakage. The "
                "noise of the supplies and of the −12-V reference, and Q2's gate leakage, are not known.\n"
                "    - Neither construction circuit has an automatic start-up, brownout or hot-plug protection; both are "
                "brought up by hand (Section 7.1).\n"))
sub("Appendix E: schematic files",
    "`fig01` and `fig21`–`fig31` are Figure 1 and the schematics",
    "`fig01`, `fig21`, `fig21b` and `fig22`–`fig31` are Figure 1 and the schematics")
INSERTS.append(("Appendix E: construction-circuit files", "| `spice/results/composite_*.json` |",
                "| `spice/runs/discrete_build/`, `spice/runs/discrete_dc/` | written by `scripts_archive/discrete_build_check.py` "
                "and `discrete_dc_check.py` when they are run, and not part of the public repository: the 51 and 92 decks of "
                "the construction circuits of Section 7.1 (Figures 35 and 36), with their logs |\n"
                "| `spice/results/discrete_build.json`, `discrete_dc.json` | the SPICE checks of the construction circuits "
                "(Section 7.1, Table 7.2): operating points, every capacitance case, noise, imbalance, trim and sine checks; "
                "`scripts_archive/fet_front_end/discrete_distortion_numbers.py` derives the numbers of Eqs. (63a)–(63c) and "
                "of the paragraphs around them from these files |\n"))
sub("Appendix E: the digitized transfer curve",
    "(`scripts_archive/overlay_digitized.py`, which also draws the readings on the rendered datasheet figures; those "
    "renderings are not part of the public repository) |",
    "(`scripts_archive/overlay_digitized.py`, which also draws the readings on the rendered datasheet figures; those "
    "renderings are not part of the public repository); and `ce3512k2_idvgs_vds2V_p4.csv`, CE3512K2's transfer curve "
    "at $V_{DS}$ = 2 V digitized from its datasheet (p4) for Section 7.1 "
    "(`scripts_archive/fet_front_end/ce3512k2_transfer_curve.py`) |")


def line_start(text, prefix):
    """Positions where a line starts with prefix."""
    hits, i = [], text.find(prefix)
    while i >= 0:
        if i == 0 or text[i - 1] == "\n":
            hits.append(i)
        i = text.find(prefix, i + 1)
    return hits


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    path, expected, dry = Path(sys.argv[1]), sys.argv[2], "--dry-run" in sys.argv
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != expected:
        sys.exit(f"{path.name} has hash {digest}, not {expected}; nothing written")
    text = raw.decode("utf-8")
    crlf = "\r\n" in text
    text = text.replace("\r\n", "\n")
    ok = True
    for what, old, new in SUBS:
        n = text.count(old)
        print(f"{'ok ' if n == 1 else 'BAD'} sub    {what}: {n}")
        ok &= n == 1
        if n == 1:
            text = text.replace(old, new)
    for what, start, end, new in BLOCKS:
        hits = line_start(text, start)
        good = len(hits) == 1
        if good:
            i = hits[0]
            if end:
                ends = [j for j in line_start(text, end) if j > i]
                good = bool(ends)
                j = ends[0] if ends else -1
            else:
                j = text.index("\n", i) + 1
        print(f"{'ok ' if good else 'BAD'} block  {what}: start {len(hits)}" + (f", ends at line {text.count(chr(10), 0, j) + 1}" if good else ""))
        ok &= good
        if good:
            text = text[:i] + new + text[j:]
    for what, prefix, new in INSERTS:
        hits = line_start(text, prefix)
        good = len(hits) == 1
        print(f"{'ok ' if good else 'BAD'} insert {what}: {len(hits)}")
        ok &= good
        if good:
            j = text.index("\n", hits[0]) + 1
            text = text[:j] + new + text[j:]
    if not ok:
        sys.exit("an anchor did not match exactly once; nothing written")
    if dry:
        print("dry run; nothing written")
        return
    if crlf:
        text = text.replace("\n", "\r\n")
    data = text.encode("utf-8")
    path.write_bytes(data)
    print(f"written; new hash {hashlib.sha256(data).hexdigest()[:12]}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
