"""Opt-in stage 7E inference; no dashboard integration and no raw output."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import joblib
from .modeling import checked_bundle
from .preprocessing import VERSION, event_text
from honeypotml.mlbridge.http_adapter import build_request, RejectedEvent


def evaluate(bundle, events):
    pipeline=checked_bundle(bundle)
    if not events:
        return []
    predicted=pipeline.predict(events)
    probabilities=pipeline.predict_proba(events) if hasattr(pipeline,'predict_proba') else None
    margins=pipeline.decision_function(events) if hasattr(pipeline,'decision_function') else None
    positive=list(pipeline.classes_).index(1)
    results=[]
    for i,label in enumerate(predicted):
        item={'prediction':'ANOMALOUS' if int(label)==1 else 'NORMAL'}
        if probabilities is not None:
            item['model_probability_anomalous']=round(float(probabilities[i,positive]),6)
        elif margins is not None:
            item['decision_margin']=round(float(margins[i]),6)
        results.append(item)
    return results


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',type=Path,required=True,help='trusted local stage 7E artifact')
    p.add_argument('--http-log',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args(argv)
    if args.out.exists():
        p.error('output_already_exists')
    if args.model.stat().st_size>128*1024*1024 or args.http_log.stat().st_size>64*1024*1024:
        p.error('input_budget_exceeded')
    bundle=joblib.load(args.model)
    checked_bundle(bundle)
    unique={};skipped=Counter();repeated=0
    with args.http_log.open('rb') as source:
        for n,line in enumerate(source,1):
            if n>10000: p.error('row_budget_exceeded')
            if len(line)>128*1024:
                skipped['oversized_line']+=1;continue
            try:
                event=json.loads(line)
                text=event_text(event)
                _,ref=build_request(event)
                fingerprint=hashlib.sha256(text.encode()).digest()
            except (ValueError,TypeError,UnicodeError):
                skipped['invalid_or_incomplete_event']+=1;continue
            if ref in unique:
                if unique[ref][0]!=fingerprint:
                    p.error('identity_content_conflict')
                repeated+=1;continue
            unique[ref]=(fingerprint,event)
    predictions=evaluate(bundle,[v[1] for v in unique.values()])
    counts=Counter(p['prediction'] for p in predictions)
    report={'stage':'7E','model_version':bundle['model_version'],'preprocessing_version':VERSION,
        'model_name':bundle['model_name'],'model_sha256':hashlib.sha256(args.model.read_bytes()).hexdigest(),
        'result_type':'EXPERIMENTAL_PREDICTIONS_NOT_GROUND_TRUTH',
        'unique_events':len(predictions),'normal':counts['NORMAL'],'anomalous':counts['ANOMALOUS'],
        'duplicate_occurrences':repeated,'skipped_by_reason':dict(skipped)}
    args.out.parent.mkdir(exist_ok=True,parents=True)
    with args.out.open('x',encoding='utf-8') as f: json.dump(report,f,indent=2)
    print(json.dumps(report,indent=2))
    return 0


if __name__=='__main__':raise SystemExit(main())

