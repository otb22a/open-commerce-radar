"""Expanded synthetic CSV stress benchmark; labels defined by construction, not the parser."""
from __future__ import annotations
import argparse
import csv
import io
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from research.benchmark import baseline, evaluate, read_predictions
from research.hybrid import verify

SCENARIOS = ('negative_difference', 'zero_match', 'upper_bound', 'over_bound',
             'leading_zero_sku', 'case_sensitive_sku', 'unicode_nfc', 'trimmed_sku',
             'quoted_comma_sku', 'quoted_newline_sku', 'reordered_headers', 'bom_crlf',
             'extra_column', 'duplicate_counted', 'normalized_duplicate', 'decimal_quantity',
             'blank_quantity', 'missing_both', 'wrong_headers', 'broken_quote')


def csv_text(rows, headers=('sku', 'quantity'), ending='\n'):
    out = io.StringIO(newline='')
    writer = csv.writer(out, lineterminator=ending)
    writer.writerow(headers)
    writer.writerows(rows)
    return out.getvalue()


def expanded_cases(seed=2029, repeats=50):
    if repeats < 1:
        raise ValueError('repeats must be positive')
    rng = random.Random(seed)
    for i in range(repeats):
        for scenario in SCENARIOS:
            sku = f'{i:04d}-صنف'
            a = rng.randint(20, 9999)
            e, c = [(sku,a)], [(sku,a)]
            x, y, status = a, a, 'matched'
            headers = ('sku','quantity')
            if scenario == 'negative_difference':
                y = a-rng.randint(1,19); c = [(sku,y)]; status='difference'
            elif scenario == 'zero_match':
                x=y=0; e=c=[(sku,0)]
            elif scenario == 'upper_bound':
                x=y=10**12; e=c=[(sku,x)]
            elif scenario == 'over_bound':
                c=[(sku,10**12+1)]; status='review'
            elif scenario == 'leading_zero_sku':
                sku=f'00{i+1}'; e=[(sku,a),(str(i+1),a+1)]; c=[(sku,a)]
            elif scenario == 'case_sensitive_sku':
                sku=f'SKU{i}'; e=[(sku,a),(sku.lower(),a+1)]; c=[(sku,a)]
            elif scenario == 'unicode_nfc':
                sku=f'café-{i}'; e=[(f'cafe\u0301-{i}',a)]; c=[(sku,a)]
            elif scenario == 'trimmed_sku':
                e=[('  '+sku+'  ',a)]; c=[(sku,a)]
            elif scenario in ('quoted_comma_sku','quoted_newline_sku'):
                sku += ',part' if scenario=='quoted_comma_sku' else '\npart'; e=c=[(sku,a)]
            elif scenario == 'reordered_headers':
                headers=('quantity','sku'); e=c=[(a,sku)]
            elif scenario == 'extra_column':
                headers=('sku','quantity','warehouse'); e=c=[(sku,a,'A')]
            elif scenario == 'duplicate_counted':
                c=[(sku,a),(sku,a+1)]; status='review'
            elif scenario == 'normalized_duplicate':
                e=[(sku,a),(' '+sku+' ',a+1)]; status='review'
            elif scenario == 'decimal_quantity':
                c=[(sku,f'{a}.0')]; status='review'
            elif scenario == 'blank_quantity':
                c=[(sku,'')]; status='review'
            elif scenario == 'missing_both':
                e=c=[]; status='review'
            elif scenario == 'wrong_headers':
                headers=('product','qty'); status='review'
            elif scenario == 'broken_quote':
                status='review'
            expected_csv, counted_csv=csv_text(e,headers),csv_text(c,headers)
            if scenario == 'bom_crlf':
                expected_csv='\ufeff'+csv_text(e,headers,'\r\n')
            elif scenario == 'broken_quote':
                counted_csv='sku,quantity\n"'+sku+','+str(a)+'\n'
            if status=='review':
                x=y=None
            yield {'id':f'exp-{i:04d}-{scenario}', 'scenario':scenario,'sku':sku,
                   'expected_csv':expected_csv,'counted_csv':counted_csv,
                   'truth':{'status':status,'expected':x,'counted':y,
                            'difference':y-x if x is not None and y is not None else None}}


def gate_metrics(data, predictions):
    gated={}; decisions={'confirmed':0,'abstained':0,'correct_abstention':0,'incorrect_abstention':0}
    for case in data:
        p, decision=verify(case,predictions.get(case['id']))
        gated[case['id']]=p; decisions[decision]+=1
        if decision=='abstained':
            key='correct_abstention' if case['truth']['status']=='review' else 'incorrect_abstention'
            decisions[key]+=1
    return {'input':evaluate(data,predictions),'gated':evaluate(data,gated),'decisions':decisions}


def stress_predictions(data, predictions):
    # Deliberately inject errors; this is not a model simulation or a model result.
    mutated={}
    for i,case in enumerate(data):
        p=dict(predictions[case['id']])
        mode=(i//len(SCENARIOS)+i%len(SCENARIOS))%5
        if mode==0: continue
        if mode==1: p['counted']=1000000000001
        elif mode==2: p['expected']=True
        mutated[case['id']]=p
    return mutated


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['baseline','export','stress','evaluate'])
    parser.add_argument('--seed',type=int,default=2029)
    parser.add_argument('--repeats',type=int,default=50)
    parser.add_argument('--predictions',type=Path)
    args=parser.parse_args()
    data=list(expanded_cases(args.seed,args.repeats))
    if args.mode=='export':
        for case in data: print(json.dumps({k:v for k,v in case.items() if k not in ('truth','scenario')},ensure_ascii=False))
        return
    if args.mode=='evaluate':
        if args.predictions is None: parser.error('--predictions is required')
        result=gate_metrics(data,read_predictions(args.predictions))
    else:
        preds={c['id']:baseline(c) for c in data}
        result=evaluate(data,preds) if args.mode=='baseline' else gate_metrics(data,stress_predictions(data,preds))
    print(json.dumps({'seed':args.seed,'repeats':args.repeats,'method':args.mode,**result},indent=2))

if __name__=='__main__': main()
