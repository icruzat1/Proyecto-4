"""Reproducible competition-oriented comparison; no firmware changes or external prices."""
import csv
import hashlib
import json
import math
from dataclasses import asdict
from pathlib import Path
import random
import statistics
from reference import Config, simulate
from compare import course_benchmark

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'evidence/competition'
FAMILIES = ('trend_up', 'trend_down', 'reversion', 'random_walk', 'shocks', 'switching')


def synthetic(family, seed, length=2048):
    rng = random.Random(seed)
    value = 128.0
    values = []
    for tick in range(length):
        noise = rng.gauss(0, 1.8)
        if family == 'trend_up':
            increment = .045 + noise
        elif family == 'trend_down':
            increment = -.045 + noise
        elif family == 'reversion':
            center = 128 + 24 * math.sin(tick / 140)
            increment = (center-value) * .035 + noise
        elif family == 'random_walk':
            increment = noise
        elif family == 'shocks':
            increment = noise + (rng.choice((-40, 40)) if tick % 256 == 128 else 0)
        else:
            direction = 1 if (tick // 256) % 2 == 0 else -1
            increment = .16 * direction + noise
        value = max(1, min(255, value + increment))
        values.append(max(1, min(255, round(value))))
    return values


def identifier(config):
    return f'{config.mode}_w{config.window}_t{config.threshold}_q{config.quantity}'


def write_csv(name, rows):
    with (OUTPUT/name).open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def evaluate_series(name, prices, candidates, split, family):
    benchmark = course_benchmark(prices)[0]
    records = []
    for config in candidates:
        result, _ = simulate(prices, config)
        records.append(dict(split=split, family=family, series=name, candidate=identifier(config),
                            **asdict(config), **result, course_buy_hold=benchmark,
                            excess_over_course=result['equity']-benchmark))
    equities = [row['equity'] for row in records]
    for row in records:
        below = sum(value < row['equity'] for value in equities)
        tied_other = sum(value == row['equity'] for value in equities)-1
        row['relative_rank'] = (below + tied_other/2) / (len(equities)-1)
    return records


def aggregate(records, candidates, split):
    result=[]
    for config in candidates:
        key=identifier(config)
        rows=[row for row in records if row['candidate']==key and row['split']==split]
        result.append(dict(candidate=key, **asdict(config),
                           mean_rank=statistics.mean(row['relative_rank'] for row in rows),
                           mean_equity=statistics.mean(row['equity'] for row in rows),
                           median_equity=statistics.median(row['equity'] for row in rows),
                           minimum_equity=min(row['equity'] for row in rows),
                           fraction_profitable=sum(row['equity']>10000 for row in rows)/len(rows),
                           fraction_beats_buy_hold=sum(row['excess_over_course']>0 for row in rows)/len(rows),
                           worst_drawdown=max(row['max_drawdown'] for row in rows)))
    return sorted(result,key=lambda row:(-row['mean_rank'],-row['mean_equity'],row['candidate']))


def main():
    OUTPUT.mkdir(parents=True,exist_ok=True)
    configs=[Config(mode,window,threshold,quantity)
             for mode in ('reversion','momentum') for window in (16,32,64)
             for threshold in (2,4,8,12) for quantity in (8,16,32,48,63)]
    configs += [Config('hold'),Config('buy_hold',quantity=63)]
    with (ROOT/'tb/practica.csv').open(newline='') as file:
        practice=[int(row['price']) for row in csv.DictReader(file)]
    records=[]
    series_hashes={}
    for split, seeds in (('development',range(100,106)),('validation',range(900,906))):
        for family in FAMILIES:
            for seed in seeds:
                name=f'{family}_{seed}'
                values=synthetic(family,seed)
                series_hashes[name]=hashlib.sha256(bytes(values)).hexdigest()
                records.extend(evaluate_series(name,values,configs,split,family))
        print('Completed',split,flush=True)
    subsets=[('full',practice),('first_half',practice[:10000]),('second_half',practice[10000:])]
    subsets += [(f'block_{i+1}',practice[i*4000:(i+1)*4000]) for i in range(5)]
    for name,values in subsets:
        records.extend(evaluate_series(name,values,configs,'practice','practice'))
    write_csv('all_results.csv',records)
    development=aggregate(records,configs,'development')
    validation=aggregate(records,configs,'validation')
    write_csv('development.csv',development)
    write_csv('validation.csv',validation)
    existing=identifier(Config('reversion',64,8,16))
    proposed=development[0]['candidate']
    by_validation={row['candidate']:row for row in validation}
    by_practice={(row['candidate'],row['series']):row for row in records if row['split']=='practice'}
    # Adoption rule fixed before running the grid. Validation is a single gate,
    # not another hyperparameter ranking used to choose a different runner-up.
    gates=dict(validation_rank=by_validation[proposed]['mean_rank']>by_validation[existing]['mean_rank'],
               practice_full=by_practice[proposed,'full']['equity']>=by_practice[existing,'full']['equity'],
               practice_second_half=by_practice[proposed,'second_half']['equity']>=by_practice[existing,'second_half']['equity'])
    selected=proposed if all(gates.values()) else existing
    family_rows=[]
    for split in ('development','validation'):
        for family in FAMILIES:
            family_records=[r for r in records if r['family']==family and r['split']==split]
            for key in dict.fromkeys((existing,proposed,selected)):
                rows=[r for r in family_records if r['candidate']==key]
                family_rows.append(dict(split=split,family=family,candidate=key,
                    mean_rank=statistics.mean(r['relative_rank'] for r in rows),
                    mean_equity=statistics.mean(r['equity'] for r in rows),
                    minimum_equity=min(r['equity'] for r in rows)))
    write_csv('family_comparison.csv',family_rows)
    summary=dict(candidate_count=len(configs),synthetic_series=72,length=2048,
                 development_seeds=list(range(100,106)),validation_seeds=list(range(900,906)),
                 development_winner=proposed,existing=existing,selected=selected,gates=gates,
                 development_top5=development[:5],validation_existing=by_validation[existing],
                 validation_proposed=by_validation[proposed],
                 practice_existing={name:by_practice[existing,name] for name,_ in subsets[:3]},
                 practice_proposed={name:by_practice[proposed,name] for name,_ in subsets[:3]},
                 series_sha256=series_hashes,
                 source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in (ROOT/'strategy/competition.py',ROOT/'strategy/reference.py',ROOT/'tb/practica.csv')})
    paired_families = []
    for family in FAMILIES:
        paired = {}
        for row in records:
            if row['split'] == 'validation' and row['family'] == family:
                if row['candidate'] in (existing, proposed):
                    paired.setdefault(row['series'], {})[row['candidate']] = row['relative_rank']
        paired_families.append([values[proposed]-values[existing] for values in paired.values()])
    bootstrap_rng = random.Random(72119)
    bootstrap = []
    for repetition in range(10000):
        resampled = [bootstrap_rng.choice(group) for group in paired_families for _ in group]
        bootstrap.append(statistics.mean(resampled))
    bootstrap.sort()
    uncertainty = dict(method='Paired bootstrap within each of six fixed synthetic families',
                       seed=72119, repetitions=10000,
                       mean_rank_difference=statistics.mean(value for group in paired_families for value in group),
                       percentile_95_interval=[bootstrap[249], bootstrap[9749]],
                       scope='Uncertainty within these synthetic generators only; not probability of winning the course competition')
    (OUTPUT/'uncertainty.json').write_text(json.dumps(uncertainty,indent=2)+'\n')
    (OUTPUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({key:summary[key] for key in ('development_winner','selected','gates','validation_existing','validation_proposed')},indent=2))

if __name__=='__main__':main()
