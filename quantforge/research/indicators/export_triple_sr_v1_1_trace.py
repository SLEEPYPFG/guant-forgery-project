"""Canonical, quality-gated Triple SR V1.1 trace for manual Pine comparison.

Each row is an entry-eligible timestamp. The decision was formed from the
previous fully completed M5 candle; decision_bar_close_utc equals the next
entry-eligible M5 open in an uninterrupted series.
"""
from pathlib import Path
import sys,importlib.util
import pandas as pd
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))
from core.data import load_ohlc

def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def export(input_file,out_file,label):
 proto=load('triple_proto_'+label,ROOT/'research/indicators/run_triple_full_protocol.py')
 df,meta=load_ohlc(input_file);x=proto.filtered(proto.enriched_triple(df),'extension_1_5atr')
 x=x[x.exec_signal!=0].copy()
 x['candidate']='TRIPLE_SR_V1_1';x['symbol']='XAUUSD';x['timeframe']='M5';x['direction']=x.exec_signal.map({1:'LONG',-1:'SHORT'})
 x['signal_id']=range(1,len(x)+1);x['entry_eligible_open_utc']=x.time;x['decision_bar_open_utc']=x.time-pd.Timedelta(minutes=5);x['decision_bar_close_utc']=x.time
 x['source_data_hash']=meta['data_hash'];x['feed']='LiteFinance MT5 supplied export';x['quality_rule']='TIA extension <=1.5 ATR; one entry per aligned HT2/HT4 state'
 cols=['candidate','signal_id','symbol','timeframe','direction','decision_bar_open_utc','decision_bar_close_utc','entry_eligible_open_utc','native_extension_atr','native_body_atr','native_movement_atr','feed','source_data_hash','quality_rule']
 x[cols].to_csv(out_file,index=False)
 return x

def main():
 allx=export(ROOT/'data/raw/GOLD m5.txt',ROOT/'reports/indicator_audits/TRIPLE_SR_V1_1_signal_trace_historical.csv','hist')
 recent=export(ROOT/'data/raw/XAUUSD_o_M5_202606010105_202607211355.csv',ROOT/'reports/indicator_audits/TRIPLE_SR_V1_1_signal_trace_recent.csv','recent')
 sample=recent[(recent.entry_eligible_open_utc>=pd.Timestamp('2026-07-13',tz='UTC'))&(recent.entry_eligible_open_utc<pd.Timestamp('2026-07-22',tz='UTC'))].head(10)
 sample[['candidate','signal_id','direction','decision_bar_close_utc','entry_eligible_open_utc','native_extension_atr']].to_csv(ROOT/'reports/indicator_audits/TRIPLE_SR_V1_1_manual_pine_sample_20260713_20260721.csv',index=False)
 print(f'historical={len(allx)}, recent={len(recent)}, manual_sample={len(sample)}')
if __name__=='__main__':main()
