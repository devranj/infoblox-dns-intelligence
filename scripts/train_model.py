"""Train Isolation Forest from a prepared features Parquet file."""
import argparse
import pandas as pd
from infoblox_dns_intelligence.ml.model import train_model, save_model
from infoblox_dns_intelligence.ml.tracking import log_training_run
from infoblox_dns_intelligence.feature_engineering.aggregator import FEATURE_COLUMNS

def main():
    p=argparse.ArgumentParser(); p.add_argument("--input",required=True); p.add_argument("--output",default="artifacts/model.joblib")
    p.add_argument("--contamination",type=float,default=0.01); p.add_argument("--mlflow",action="store_true")
    p.add_argument("--experiment",default="infoblox-dns-intelligence"); a=p.parse_args()
    frame=pd.read_parquet(a.input); model,metrics=train_model(frame,contamination=a.contamination); save_model(model,a.output)
    print(metrics)
    if a.mlflow: print("MLflow run:",log_training_run(model,frame[FEATURE_COLUMNS],metrics,a.experiment))
if __name__=="__main__": main()
