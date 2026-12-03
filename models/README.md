# Trained model artifacts

The three JSON booster files in this directory are the XGBoost models produced by the corrected chronological training/evaluation notebook. The backend loads these JSON files and the matching joblib feature-list/threshold metadata. The three feature-list files contain the same ordered seven-feature schema because all models use the same inputs.

The stockout classification threshold (0.39) was selected on the validation partition. The held-out test results and split metadata are saved under `results/xgboost_evaluation/`.

The `.pkl` files are trusted project metadata artifacts. Do not load pickle/joblib files from untrusted sources.
