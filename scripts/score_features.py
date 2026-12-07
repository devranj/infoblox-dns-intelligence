"""Score a Parquet feature dataset using a saved model."""
import argparse
import pandas as pd
from infoblox_dns_intelligence.ml.model import load_model, predict

def main():
    p=argparse.ArgumentParser(); p.add_argument("--model",required=True); p.add_argument("--input",required=True); p.add_argument("--output",default="artifacts/predictions.csv"); a=p.parse_args()
    model=load_model(a.model); features=pd.read_parquet(a.input); result=predict(model,features)
    result.to_csv(a.output,index=False); print(f"Wrote {len(result)} predictions to {a.output}")
if __name__=="__main__": main()
