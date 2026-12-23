# Processed data

No separate processed CSV is stored here. The fitted preprocessing pipeline is serialized with the trained model in `../../ml_model/models/upi_shield_fraud_model.joblib` and is reused for inference. Its documented transformations use only PaySim `step`, `type`, and `amount` fields. Source provenance, license, schema, and limitations are recorded in `../raw/README.md` and `../../DATASET_DOCUMENTATION.md`.
