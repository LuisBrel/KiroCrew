#!/usr/bin/env python3
"""Illustrative one-time purchase model. Not a sales forecast or tax advice."""
from __future__ import annotations
import argparse, json
from decimal import Decimal, InvalidOperation

def model(price: Decimal, buyers: int, tax: Decimal, commission: Decimal,
          refund_rate: Decimal, support_minutes: Decimal, hourly_cost: Decimal,
          acquisition_per_buyer: Decimal, fixed_cost: Decimal) -> dict[str,str]:
    numbers=[price,tax,commission,refund_rate,support_minutes,hourly_cost,acquisition_per_buyer,fixed_cost]
    if any(not n.is_finite() for n in numbers): raise ValueError('All inputs must be finite')
    if price<=0 or buyers<0 or any(n<0 for n in numbers): raise ValueError('Price must be positive; other inputs nonnegative')
    if commission>1 or refund_rate>1: raise ValueError('Commission/refund fraction must be between zero and one')
    if tax>1: raise ValueError('Tax is a fraction (0.20 for 20%), not a percentage')
    before_tax=price/(1+tax)
    net_per_buyer=before_tax*(1-commission)*(1-refund_rate)
    variable_per_buyer=support_minutes/60*hourly_cost+acquisition_per_buyer
    contribution=net_per_buyer-variable_per_buyer
    vals={'customer_spend':price*buyers,'modeled_proceeds_before_other_costs':net_per_buyer*buyers,
          'variable_costs':variable_per_buyer*buyers,'contribution_per_buyer':contribution,
          'after_modeled_fixed_costs':contribution*buyers-fixed_cost}
    return {k:str(v.quantize(Decimal('0.01'))) for k,v in vals.items()}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name,default in [('price','39.99'),('tax','0.20'),('commission','0.15'),('refund-rate','0.05'),
                         ('support-minutes','8'),('hourly-cost','20'),('acquisition-per-buyer','5'),('fixed-cost','0')]:
        p.add_argument('--'+name,default=default)
    p.add_argument('--buyers',type=int,default=100)
    a=p.parse_args()
    try:
        result=model(Decimal(a.price),a.buyers,Decimal(a.tax),Decimal(a.commission),Decimal(a.refund_rate),
                     Decimal(a.support_minutes),Decimal(a.hourly_cost),Decimal(a.acquisition_per_buyer),Decimal(a.fixed_cost))
    except (ValueError,InvalidOperation) as e: p.error(str(e))
    print(json.dumps({'currency':'illustrative EUR','assumptions':vars(a),'results':result,
        'warnings':['Not MRR; one-time purchases need new buyers.','Actual Apple tax/proceeds/fee treatment may differ.',
                    'Fixed development/maintenance cost defaults to zero: enter a real budget before decisions.',
                    '15% commission is not automatic eligibility/acceptance.']},indent=2))
