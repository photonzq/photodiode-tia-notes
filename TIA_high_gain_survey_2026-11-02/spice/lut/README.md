# Running the look-up netlists in LTspice from the command line

This folder holds the netlists of the SPICE look-up table of the note, Table A.11 in Appendix A.11. There is one folder per case of Table 6.10, named after the transimpedance, the photodiode capacitance and the simulated design, for example `100M_1000pF_IF3601-composite`. This page shows how to run an LTspice netlist without opening LTspice's window, what LTspice writes, and how the bandwidth, peaking, phase margin and excess noise of Table A.11 follow from its output. The script `scripts_archive/run_ltspice_case.py` does all of this for one case; besides LTspice it needs only Python 3 and NumPy.

The netlists for LTspice end in `.net`. They run from these files alone, with LTspice's own library for the Analog Devices models. The decks that end in `.cir` are for ngspice and also need the vendors' models; the last section describes them. All runs of the note used LTspice 26.1.1 for Windows, which Analog Devices distributes free of charge.

## One circuit, four netlists

Each case is one circuit, written out four times. Every netlist here holds a single analysis, and the loop gain needs two separate injections. The four netlists therefore differ only in which AC source is set to 1 and in their analysis line.

| Netlist | AC source set to 1 | Analysis | What it gives |
|---|---|---|---|
| `zt.net` | `Iph`, the photocurrent | `.ac dec 40 1 1e+10` | `V(oa)`, the transimpedance $Z_T(f)$ in ohms |
| `loop_v.net` | `Vinj`, the injected voltage | `.ac dec 40 1 3e+10` | `V(oa)` and `V(fb)`, the voltages on both sides of `Vinj` |
| `loop_i.net` | `Iinj`, the injected current | `.ac dec 40 1 3e+10` | `I(Vinj)`, the part of the injected current that flows towards the output |
| `noise.net` | `Iph`, as the source to which the noise is referred | `.noise V(oa) Iph dec 50 1 ...` | `I(inoise)`, the input-referred noise current density in A/√Hz |

`dec 40 1 1e+10` asks for 40 points per decade from 1 Hz to 10 GHz. The noise analysis runs from 1 Hz to ten times the band $B$ of the case, and at least to 1 kHz.

The nodes have the same names in every case. `inm` is the summing node at the amplifier's inverting input, `fb` is the feedback node and `oa` is the amplifier's output. `RF` and `CF` run from `fb` to `inm`. `CX`, from `inm` to ground, is the photodiode's capacitance plus 1 pF of stray capacitance; the photodiode has no shunt resistance. `Iph` drives the photocurrent from ground into `inm`, and `RL` loads the output with 10 kΩ. `Vinj` sits in series between `oa` and `fb`, and `Iinj` drives into `fb`. Both are zero at DC, so they leave the operating point alone.

An op-amp case calls the vendor's model as `XU1` from LTspice's own library, for example with `.lib LTC2.lib` for LTC6268-10. A composite case holds the JFET's model card in the netlist itself and builds the circuit of Section 9.5 of the note. J1 works in common source with its gate at `inm`, and J2 is its cascode, with its gate at 2.5 V. `RD` feeds the drain from 15 V, and an ideal integrator (`G2`, `CC` and `RCC`), buffered by `E3`, drives `oa`. The first comment lines of each netlist name the case, $R_F$, $C_F$, $C_D$ and the source of the model.

Every netlist sets `.temp 25` and `.options plotwinsize=0 numdgt=15`. The first runs the circuit at 25 °C. The two options turn off LTspice's compression of the stored results and store the results in double precision. The netlists with InterFET's IF3601-M card also set `.options gmin=1.32p`, the minimum conductance that InterFET suggests for that card. The composites give the DC solver a starting point with `.nodeset`.

## Running a netlist from the command line

Batch mode lets a script run hundreds of cases in a few minutes, with every input and output on disk. In PowerShell, from the root folder of the note:

```powershell
cd spice\lut\100M_1000pF_IF3601-composite
& "$env:LOCALAPPDATA\Programs\ADI\LTspice\LTspice.exe" -b -ascii zt.net
```

In `cmd.exe` the second line reads `"%LOCALAPPDATA%\Programs\ADI\LTspice\LTspice.exe" -b -ascii zt.net`. `%LOCALAPPDATA%\Programs\ADI\LTspice\` is LTspice's per-user install location. The scripts also accept the program's path in the environment variable `LTSPICE`.

The flag `-b` runs the netlist in batch mode: LTspice opens no window, and the command returns when the run has finished. The flag `-ascii` makes LTspice write its results as text instead of binary. Run the command in the netlist's folder, because LTspice writes its output beside the netlist:

- `zt.raw` holds the results of the analysis.
- `zt.op.raw` holds the DC operating point that LTspice solved before the AC or noise analysis.
- `zt.log` is the log.

From Python the same run is one call, as in `run_netlist` of the script:

```python
subprocess.run([exe, "-b", "-ascii", "zt.net"], cwd=case_folder)
```

LTspice finds the files named by `.lib` in its own library, which LTspice 26 keeps in `%LOCALAPPDATA%\LTspice\lib\sub\`. The JFET cases need no library. To look at the curves instead, open the `.net` file in LTspice's window, which shows it as text, and run it there.

In a folder that a cloud client synchronizes, LTspice now and then cannot open a netlist that was written a moment before. It then reports "Could not open input circuit for reading" and writes no raw file. The scripts repeat such a run after 2 s, up to four attempts in all.

## What the log says

The log records what LTspice actually did, so it is the first thing to read when a number looks wrong. For `zt.net` of the IF3601 composite at 100 MΩ on the 1-nF photodiode it begins:

```
LTspice 26.1.1 for Windows
Circuit: ...\100M_1000pF_IF3601-composite\zt.net
Options:plotwinsize=0 numdgt=15 gmin=1.32p
solver = Normal
tnom = 27
temp = 25
method = trap
gmin = 1.32e-12
AsciiRawFile = true
Direct Newton iteration succeeded in finding operating point.
Total elapsed time: 0.375 seconds.
```

`tnom` is the temperature at which the models' parameters hold. It is LTspice's default of 27 °C unless a model sets its own. `temp` is the temperature of the run, and LTspice scales the temperature-dependent parameters from one to the other. The gate saturation current of InterFET's card, for example, falls from 2.44 pA at 27 °C to 1.79 pA at 25 °C. The line about the operating point says how the DC solution was found: directly, or by stepping the minimum conductance ("Gmin stepping"). A run that reads a library lists it under "Files loaded", and errors appear as lines that contain the word "error".

## What the raw file holds

The raw file holds the numbers. Its header for `zt.net` reads, in part:

```
Plotname: AC Analysis
Flags: complex double forward log nocompression
No. Variables: 31
No. Points:          401
Command: Linear Technology Corporation LTspice
Variables:
	0	frequency	frequency
	1	V(b2)	voltage
	...
	6	V(oa)	voltage
	...
Values:
0		1.000000000000000e+00,0.000000000000000e+00
	0.000000000000000e+00,0.000000000000000e+00
	...
```

The flags say that the values are complex, as in any AC analysis, stored in double precision and uncompressed, on a logarithmic frequency axis. The variables are numbered from 0, and the first is the frequency. After `Values:` each frequency point starts with its index, followed by the frequency on the same line and then by one line for each further variable. In an AC analysis every value is a pair `re,im`. LTspice 26.1.1 writes the raw and log files as 8-bit text; some earlier versions wrote them in UTF-16, and the script reads both. `read_raw` in the script turns the file into the list of names and an array with one row per frequency.

The raw file of a noise analysis holds real values. Its variable `gain` is the transfer from the input source to the output, here $|V(oa)/I_{ph}|$ in ohms. One variable per noise source follows, each the output noise density that this source produces alone. `v(RL)` is the load resistor's, and for a JFET `v(J1.sid)` is its channel noise, `v(J1.fid)` its flicker noise (zero for a card without flicker parameters) and `v(J1.sig)` the shot noise of its gate current; `v(J1)` is J1's total. Then come the total output noise `v(onoise)` in V/√Hz and the input-referred noise, which is `v(onoise)` divided by `gain`. LTspice names the input-referred noise `I(inoise)` when the input source is a current source, as here, and `V(inoise)` when it is a voltage source.

The operating-point file `zt.op.raw` holds a single point: every node voltage and device current. For the IF3601 composite at 100 MΩ it gives `Id(J1)` = 5.000 mA and `Ig(J1)` = −8.567 pA. The shot noise of that gate current, $\sqrt{2qI_G}$ = 1.66 fA/√Hz with $q$ the electron charge, appears in `noise.raw` as `v(J1.sig)` = 1.66 × 10⁻⁷ V/√Hz at 1 Hz, which is 1.66 fA/√Hz times the gain of 10⁸ Ω.

## From the raw files to the numbers of Table A.11

**The transimpedance.** With the photocurrent source at 1 A, `V(oa)` in `zt.raw` is the transimpedance $Z_T(f)$. Its magnitude at the first frequency, 1 Hz, is the reference, close to $R_F$. The −3 dB bandwidth is the first frequency at which $|Z_T|$ falls below $|Z_T(1\ \mathrm{Hz})|/\sqrt{2}$, interpolated linearly in $\log f$ between the two points around it. The peaking is $20\log_{10}\left(\max|Z_T|/|Z_T(1\ \mathrm{Hz})|\right)$ in dB.

**The loop gain.** Middlebrook's double injection measures the loop gain at the amplifier's output without opening the loop. `Vinj fb oa` makes $V(fb)-V(oa)$ equal to the injected voltage, `Iinj 0 fb` drives the injected current into `fb`, and `I(Vinj)` is the current through `Vinj` from `fb` to `oa`. From `loop_v.raw` the voltage ratio is $T_v=-V(oa)/V(fb)$. From `loop_i.raw` the current ratio is $T_i=I/(1-I)$, with $I$ the value of `I(Vinj)`. The loop gain is

$$
T=\frac{T_vT_i-1}{T_v+T_i+2}=\frac{T_vI-1+I}{T_v-T_vI+2-I}.
$$

The second form, multiplied through by $1-I$, stays finite for the composites, whose ideal output stage takes the whole injected current ($I$ = 1). The crossover $f_c$ is where $|T|$ first falls through 1, interpolated in $\log|T|$ against $\log f$. The phase margin is $180° + \arg T(f_c)$, taken as the principal value at the crossover itself rather than unwrapped from 1 Hz. ngspice's small-signal form of the OPA818 model has an open-loop pole in the right half-plane near 25 kHz, which turns the phase by 180° far below the crossover and would offset an unwrapped phase by 360°. The gain margin is $-20\log_{10}|T|$ where $T$ next crosses the negative real axis.

**The excess noise.** The excess noise $\Delta N$ of Eq. (16) of the note compares the input-referred noise power in the band with that of $R_F$ alone:

$$
\Delta N=10\log_{10}\frac{\int_{1\ \mathrm{Hz}}^{B}i_n^2(f)\,df}{\left(4k_BT/R_F\right)\left(B-1\ \mathrm{Hz}\right)}.
$$

Here $i_n$ is `I(inoise)` in A/√Hz, $k_B$ is Boltzmann's constant and $T$ = 298.15 K. The integral is the trapezoid rule over the simulated points, with the values at 1 Hz and at $B$ interpolated in $\log f$. $B$ is the band of the case: the bandwidth of benchmark 1, the variable-gain commercial amplifier of Section 6.10, at that transimpedance. It is 500 kHz at 10 kΩ, 400 kHz at 100 kΩ, 200 kHz at 1 MΩ, 50 kHz at 10 MΩ, 7 kHz at 100 MΩ and 1.1 kHz at 1 GΩ. The script reads it from `data/results/spice_lut.json`.

## The script

`scripts_archive/run_ltspice_case.py` runs the four netlists of a case, post-processes them as above, and prints the stored values of `data/results/spice_lut.json` beside its own. From the root folder of the note:

```
python scripts_archive/run_ltspice_case.py spice/lut/100M_1000pF_IF3601-composite
```

```
Case 100M_1000pF_IF3601-composite: R_F = 1e+08 ohm, band B = 7000 Hz (from spice_lut.json)
  ran zt.net in 1.1 s (LTspice 26.1.1 for Windows); no errors in the log
  ran loop_v.net in 1.1 s (LTspice 26.1.1 for Windows); no errors in the log
  ran loop_i.net in 1.0 s (LTspice 26.1.1 for Windows); no errors in the log
  ran noise.net in 1.1 s (LTspice 26.1.1 for Windows); no errors in the log
  operating point (zt.op.raw): V(d) = 5, V(inm) = -0.4243, V(oa) = -0.4252, V(x) = 2.924, Id(J1) = 0.005, Ig(J1) = -8.567e-12
  quantity                                     this run         stored   difference
  f_-3dB of the transimpedance (Hz)             7032.16        7032.16     0.00e+00
  peaking (dB)                                    0.000          0.000     0.00e+00
  loop-gain crossover (Hz)                      11506.4        11506.4     0.00e+00
  phase margin (deg)                              65.39          65.39     0.00e+00
  gain margin (dB)                                70.00          70.00     0.00e+00
  Delta N over [1 Hz, B] (dB)                     2.669          2.669     0.00e+00
```

`--band B` sets the band in Hz, `--ltspice PATH` gives the program, and `--no-run` post-processes the raw files already in the folder. A run rewrites the `.raw` and `.log` files of the case folder; they are not part of the repository. The script's functions can also be used one at a time, for example to plot a case:

```python
import sys
from pathlib import Path

sys.path.insert(0, "scripts_archive")
import run_ltspice_case as lt

case = Path("spice/lut/100M_1000pF_IF3601-composite")
zt = lt.read_raw(case / "zt.raw")
f = zt["data"][:, 0].real
z_t = lt.col(zt, "V(oa)")       # the complex transimpedance in ohms
print(lt.f3_peak(f, z_t))       # the -3 dB frequency in Hz and the peaking in dB
```

`scripts_archive/hg_spice_lut.py` wrote these netlists and produced Table A.11 with the same arithmetic. The script reproduced every stored value exactly in four cases: the IF3601 composite at 100 MΩ on 1 nF and at 10 kΩ on 680 pF, the BF862 composite at 1 MΩ on 100 pF, and LTC6268-10 at 100 MΩ on 6.8 pF.

## The ngspice decks

The cases whose design uses a Texas Instruments model hold ngspice decks instead: `zt.cir`, `loop.cir` and `noise.cir`. Their `.control` blocks write text tables with `wrdata`, named `zt.txt`, `vinj.txt`, `iinj.txt` and `noise.txt`, with one column per quantity after the frequency. `loop.cir` runs both injections in turn and switches the sources with `alter`. The decks include the vendor's model from `spice/lut/_models/`, a copy translated for ngspice that `hg_spice_lut.py` writes from the downloaded model. The models themselves are not part of the repository, and `spice/models/README.md` gives where to download each. `hg_spice_lut.py` runs these decks through ngspice's shared library, and their post-processing is the same as above.
