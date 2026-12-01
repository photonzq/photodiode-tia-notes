"""DC-coupled variant of Section 7.1, with local inverting-input bias trim.

A compensated 3:4 divider translates the drain into OPA859's common-mode
range. Local gain 4/3 restores the RF gain; P2 injects the adjustable offset
through RG2, with RF2 retaining negative feedback. Model scope is identical
to discrete_build_check.py, with explicit added resistors and capacitors.
"""
import json
from itertools import product
from scipy.optimize import brentq

from ngspice_shared import NgSpice
import discrete_build_check as ac

OUT = ac.SPICE / 'runs' / 'discrete_dc'
TRIM_FRACTION = 0.55


def circuit(cd=1e-12, cf=0.55e-12, cn=12e-12, vinj=0, iinj=0,
            imbalance=0, fraction=None, ct=2.4e-12, cb=0.2e-12):
    fraction = TRIM_FRACTION if fraction is None else fraction
    text = ac.circuit(cd=cd, cf=cf, cn=cn, vinj=vinj, iinj=iinj,
                      imbalance=imbalance, rd=750)
    text = text.replace('RBI bi 0 10k\n', '')
    text = text.replace("XB " + ac.VENDOR_MODELS['OPA859']['inst'].format(p='bi', n='oa', o='oa'),
                        "XB " + ac.VENDOR_MODELS['OPA859']['inst'].format(p='bi', n='bm', o='oa'))
    text = text[:text.index('RCA d ca1')]
    text += f'''* DC level translation, nominal alpha=3/4
VREF ref 0 -12
RT d bi 1k
RB bi ref 3k
CT d bi {ct:.10g}
CB bi ref {cb:.10g}
* Local non-inverting stage, gain 4/3 at RF
RF2 oa bm 100
RG2 bm trim 300
* P2: 100-ohm multiturn across ground and +2.5 V
RP2TOP 0 trim {100*fraction:.10g}
RP2BOT trim vcc {100*(1-fraction):.10g}
CTRIM trim 0 100n
CTRIMH trim 0 100p
'''
    return text


def main():
    global TRIM_FRACTION
    ac.prepared_model('OPA859', ac.SPICE)
    ng = NgSpice()
    out = {'scope': 'Constructed CE3512K2, TI OPA859; lumped estimates, no hardware validation.'}
    def point(name, **kw):
        return ac.point(ng, name, build=circuit, root=OUT,
                        op_extra='v(trim) v(bm) i(vref)', **kw)
    TRIM_FRACTION = float(brentq(lambda f: point('trim_adjust', fraction=f)['op']['v(oa)'],
                                0.05, 0.95, xtol=1e-7))
    out['trim_fraction'] = TRIM_FRACTION
    out['nominal'] = point('nominal')
    print('NOMINAL', json.dumps(out['nominal']), flush=True)
    out['corners'] = {}
    for cd, cf, cn in product((.8, 1., 1.2), (.45, .55, .65), (11.76, 12., 12.24)):
        name = f'CD{cd}_CF{cf}_CN{cn}'
        out['corners'][name] = point(name, cd=cd*1e-12, cf=cf*1e-12, cn=cn*1e-12)
    for cd, cf, cn, ct, cb in product((.8, 1.2), (.45, .65), (11.76, 12.24), (2.3, 2.5), (.1, .3)):
        name = f'CD{cd}_CF{cf}_CN{cn}_CT{ct}_CB{cb}'
        out['corners'][name] = point(name, cd=cd*1e-12, cf=cf*1e-12, cn=cn*1e-12,
                                     ct=ct*1e-12, cb=cb*1e-12)
    vals = list(out['corners'].values())
    out['worst'] = dict(pm_deg=min(v['loop']['pm_deg'] for v in vals),
                       gm_dB=min(v['loop']['gm_dB'] for v in vals),
                       f3_MHz=min(v['upper_response']['f3_MHz'] for v in vals),
                       peak_dB=max(v['upper_response']['peak_dB'] for v in vals))
    print('WORST', len(vals), out['worst'], flush=True)
    out['noise'] = ac.noise(ng, build=circuit, root=OUT)
    print('NOISE', out['noise'], flush=True)
    out['imbalance'] = {str(i):point(f'imbalance_{i:+g}uA', imbalance=i*1e-6)
                        for i in (-100, -10, 10, 100)}
    out['trim_endpoints'] = {str(f):point(f'trim_{f}', fraction=f) for f in (.05, .95)}
    out['tones'] = {f'{f/1e6:g}MHz_{v:g}V':ac.tone(ng, f, v, build=circuit, root=OUT, nominal_name='nominal')
                    for f in (100e6, 150e6) for v in (.02, .1, .5)}
    print('TONES', out['tones'], flush=True)
    assert out['worst']['pm_deg'] >= 45
    assert out['worst']['gm_dB'] >= 3
    assert out['worst']['f3_MHz'] >= 150
    assert out['worst']['peak_dB'] <= 1
    (ac.SPICE/'results'/'discrete_dc.json').write_text(json.dumps(out, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
