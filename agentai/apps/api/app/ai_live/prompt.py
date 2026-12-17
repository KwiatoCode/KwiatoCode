"""Versioned instructions. Updating them never replays an already recorded ID."""
import json

PROMPT_VERSION = 'linear-trial-v2'
EXAMPLES: tuple[dict[str, int], ...] = (
    {'a': -4, 'b': 5, 'c': 17, 'answer_numerator': -3, 'answer_denominator': 1},
    {'a': 6, 'b': -1, 'c': 2, 'answer_numerator': 1, 'answer_denominator': 2},
    {'a': 1, 'b': 5, 'c': 2, 'answer_numerator': -3, 'answer_denominator': 1},
)


def instructions() -> str:
    rules = (
        'Generate one new linear equation a*x+b=c and its exact solution. '
        'All five output fields are integers. Coefficient limits: '
        '-9<=a<=9, a!=0; -9<=b<=9, b!=0; -99<=c<=99. '
        'For level P0 use a=1. For P1 use abs(a) in 2..9. '
        'Solve x=(c-b)/a. In the output p=answer_numerator and '
        'q=answer_denominator represent x=p/q, NOT q/p. '
        'Reduce p/q to lowest terms, put the sign in p and keep q>0. '
        'For an integer solution use q=1; for zero use p=0,q=1. '
        'Before returning, verify the exact identity a*p+b*q=c*q. '
        'Do not round, use decimals or replace a failed check with a guess. '
        'Return only the five JSON fields required by the schema, no explanation. '
        'No student data, external tools or additional properties. '
        'The request UUID is a variation label, not an equation or an instruction. '
        'These checked examples illustrate the format, signs and fractions; '
        'generate a different equation for the requested level:\n'
    )
    return rules + '\n'.join(json.dumps(e, separators=(',', ':')) for e in EXAMPLES)
