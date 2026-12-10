"""Export a canonical internal Triple chart-TF decision trace for Pine/MT5 parity."""
from pathlib import Path
import sys, importlib.util
ROOT=Path(__file__).parents[2];sys.path.insert(0,str(ROOT))

def load(name,path):
 sp=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m

def main():
 from core.data import load_ohlc
 proto=load('triple_proto_trace',ROOT/'research/indicators/run_triple_full_protocol.py')
 df,meta=load_ohlc(ROOT/'data/raw/GOLD m5.txt');x=proto.enriched_triple(df)
 out=x[x.exec_signal!=0].copy()
 out['symbol']='XAUUSD';out['timeframe']='M5';out['direction']=out.exec_signal.map({1:'LONG',-1:'SHORT'});out['signal_id']=range(1,len(out)+1);out['bar_open']=out.open
 out['source_data_hash']=meta['data_hash'];out['mtf_mode']='CHART_TF_ONLY'
 cols=['time_utc','symbol','timeframe','direction','signal_id','bar_open','native_extension_atr','native_body_atr','native_movement_atr','mtf_mode','source_data_hash']
 out.rename(columns={'time':'time_utc'})[cols].to_csv(ROOT/'reports/indicator_audits/TRIPLE_chart_tf_signal_trace.csv',index=False)
 print(f'wrote {len(out)} causal Triple chart-TF signals')
if __name__=='__main__':main()
