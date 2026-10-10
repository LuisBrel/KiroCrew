"""Fixed, offline educational calculation. Input is data, never executable code."""
import json, math, random, statistics, sys

def run(d):
    for k,lo,hi in [('n_small',2,2000),('n_large',2,2000),('repetitions',2,2000),('seed',0,2**32-1)]:
        if type(d.get(k)) is not int or not lo<=d[k]<=hi:raise ValueError('invalid '+k)
    if d['repetitions']*(d['n_small']+d['n_large'])>1000000:raise ValueError('computation limit')
    rng=random.Random(d['seed'])
    small=[sum(rng.gauss(0,1) for _ in range(d['n_small']))/d['n_small'] for _ in range(d['repetitions'])]
    large=[sum(rng.gauss(0,1) for _ in range(d['n_large']))/d['n_large'] for _ in range(d['repetitions'])]
    a=statistics.stdev(small);b=statistics.stdev(large)
    return {'parameters':d,'synthetic':True,'sd_small':a,'sd_large':b,'observed_ratio':b/a,'theoretical_ratio':math.sqrt(d['n_small']/d['n_large']),'means_small':small,'means_large':large,'python':sys.version,'assumptions':['independent standard normal draws','same population variance','sample SD across repeated means'],'method':'Python random.Random.gauss; statistics.stdev (R-1 denominator).'}

if __name__=='__main__':
    raw=sys.stdin.buffer.read(10000)
    print(json.dumps(run(json.loads(raw)),allow_nan=False))
