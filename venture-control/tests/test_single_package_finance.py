"""Pure deterministic calculations and persisted-data validation, not market evidence."""
import importlib.util
import json
from pathlib import Path
import pytest
ROOT=Path(__file__).parents[1]
spec=importlib.util.spec_from_file_location('single_finance',ROOT/'records/finance.py')
F=importlib.util.module_from_spec(spec);spec.loader.exec_module(F)
def values():return {'name':'Owner scenario','currency':'EUR','opening_cash':'1000.00','monthly_revenue':'125.50','monthly_cost':'250.75','months':12,'assumptions':['Constant monthly inputs'],'sources':['Owner estimate, unverified']}

def test_exact_arithmetic_and_forecast_identity():
 r=F.calculate(values())
 assert r['net_monthly']=='-125.25' and r['months'][0]['cash']=='874.75'
 assert r['months'][-1]['cash']=='-503.00' and r['runway_months']=='7.98'
 assert r['classification']=='forecast-not-actuals' and r['financial_commitment_authorized'] is False
 assert F.parse_saved(json.dumps(r))==r

@pytest.mark.parametrize('field,value',[('opening_cash','NaN'),('opening_cash','Infinity'),('monthly_revenue',12.5),('monthly_cost',True),('monthly_cost','-1'),('monthly_cost','1.234'),('months',True),('months',0),('months',121),('currency',''),('currency','EURO'),('assumptions',[]),('sources',[]),('name',''),('name','x'*161),('sources',['x'*1001]),('monthly_cost','1e30')])
def test_invalid_or_unbounded_inputs_rejected(field,value):
 v=values();v[field]=value
 with pytest.raises(F.ScenarioError):F.calculate(v)


def test_no_burn_is_not_invented_finite_runway():
 v=values();v['monthly_revenue']='300';r=F.calculate(v)
 assert r['runway_months'] is None and r['burn_monthly']=='0.00'


def test_fractional_money_roundtrips_as_decimal_strings():
 v=values();v.update(opening_cash='0.30',monthly_revenue='0.10',monthly_cost='0.20',months=3)
 assert F.calculate(v)['months'][-1]['cash']=='0.00'

@pytest.mark.parametrize('key,value',[('net_monthly','100000'),('classification','verified-actuals'),('financial_commitment_authorized',True),('months',[])])
def test_saved_fabricated_derivations_are_not_trusted(key,value):
 r=F.calculate(values());r[key]=value
 with pytest.raises(F.ScenarioError):F.parse_saved(json.dumps(r))

# ids keep PYTEST_CURRENT_TEST under Windows' 32767-character environment limit.
@pytest.mark.parametrize('value',[None,{},'{}','not json','[]','x'*140000,'['*60000+']'*60000],
                         ids=['none','dict','empty-object','not-json','list','oversized','deeply-nested'])
def test_malformed_saved_content_refused(value):
 with pytest.raises(F.ScenarioError):F.parse_saved(value)


def test_unknown_fields_not_silently_accepted():
 v=values();v['approve_spend']=True
 with pytest.raises(F.ScenarioError):F.calculate(v)


def test_money_formatting_independent_of_global_decimal_precision():
 from decimal import localcontext
 # Use this module's real public function and an explicit synthetic scenario.
 data={'name':'Decimal context test','currency':'EUR','opening_cash':'123456789012345.67','monthly_revenue':'100.00','monthly_cost':'200.00','months':2,'assumptions':['constant'],'sources':['owner estimate']}
 from records.finance import calculate
 expected=calculate(data)
 with localcontext() as context:
  context.prec=3
  assert calculate(data)==expected
