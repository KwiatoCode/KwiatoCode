"""Fixed model recipes; hashing prevents request fragments in saved vocabularies."""
from __future__ import annotations
import json
import math
import re
from collections import Counter
from urllib.parse import unquote
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import HashingVectorizer, TfidfTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.dummy import DummyClassifier
from .preprocessing import VERSION, Fields, canonical, from_event

MODEL_VERSION = 'sensor-http-experiment-1.0.1'
SEED = 42
HASH_FEATURES = 65536


class CanonicalInput(BaseEstimator, TransformerMixin):
    def __init__(self, version=VERSION):
        self.version=version

    def fit(self, X, y=None):
        self.is_fitted_ = True
        return self

    def transform(self, X):
        if self.version != VERSION:
            raise ValueError('preprocessing_version_mismatch')
        return [canonical(x if isinstance(x, Fields) else from_event(x)) for x in X]


def structural_row(text):
    method,path,query,ctype,agent,body=json.loads(text)
    row=[float(method==m) for m in ('GET','POST','PUT','HEAD','OPTIONS','DELETE')]
    row.extend([float('application/x-www-form-urlencoded' in ctype.lower()),
                float('json' in ctype.lower()),len(agent)])
    for value in (path,query,body):
        decoded=unquote(unquote(value)).lower()
        counts=Counter(decoded)
        n=len(decoded)
        entropy=-sum((v/n)*math.log2(v/n) for v in counts.values()) if n else 0
        row.extend([len(value),n,entropy,value.count('%'),decoded.count('&'),
                    decoded.count('='),decoded.count("'"),decoded.count('"'),
                    decoded.count('<'),decoded.count('>'),decoded.count('../'),
                    decoded.count(';'),decoded.count('|'),decoded.count('('),
                    decoded.count('\\'),sum(ord(c)>127 for c in decoded),
                    len(re.findall(r'\b(?:select|union|script|sleep|or|and)\b',decoded))])
    return row


class StructuralFeatures(BaseEstimator, TransformerMixin):
    def fit(self, X, y=None):
        self.is_fitted_ = True
        return self

    def transform(self, X):
        return np.asarray([structural_row(t) for t in X],dtype=np.float64)


def text_features():
    return Pipeline([
        ('input',CanonicalInput()),
        ('hash',HashingVectorizer(analyzer='char',ngram_range=(3,4),n_features=HASH_FEATURES,
                                 alternate_sign=False,norm=None,lowercase=True)),
        ('tfidf',TfidfTransformer(sublinear_tf=True)),
    ])


def estimators():
    # One predeclared setting each; no tuning on test/control results.
    return {
        'majority':DummyClassifier(strategy='most_frequent',random_state=SEED),
        'logistic_regression':LogisticRegression(C=1.0,max_iter=1500,class_weight='balanced',
                                                 random_state=SEED,solver='liblinear'),
        'linear_svm':LinearSVC(C=1.0,class_weight='balanced',random_state=SEED,max_iter=5000,dual='auto'),
        'extra_trees_structural':ExtraTreesClassifier(n_estimators=200,max_depth=24,
            min_samples_leaf=5,class_weight='balanced',random_state=SEED,n_jobs=2),
    }


def assemble(features, classifier):
    return Pipeline(features.steps+[('classifier',classifier)])


def checked_bundle(bundle):
    if not isinstance(bundle,dict) or bundle.get('preprocessing_version')!=VERSION or bundle.get('model_version')!=MODEL_VERSION:
        raise ValueError('model_contract_mismatch')
    return bundle['pipeline']
