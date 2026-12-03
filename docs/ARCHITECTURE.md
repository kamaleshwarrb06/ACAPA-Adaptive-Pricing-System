# ACAPA architecture

The implementation is composed of two complementary paths:

1. **Prediction and state-comparison path.** The FastAPI service loads the three XGBoost models, prepares current product features from PostgreSQL, predicts future demand, stockout probability and delivery delay, and computes the associated state/prediction conflict and stability signals.
2. **Transaction-driven stabilization path.** PostgreSQL row-level triggers log operational changes and publish a committed notification. The separate worker retrieves the change, derives a four-dimensional transaction gradient, reconstructs a rolling stream, evaluates desired stabilization and candidate control directions, and selects an advisory authority outcome.

The paths are not represented as a single jointly trained model or a single fused end-to-end controller. The transactional service exposes candidate evaluation and does not automatically write a new product price.
