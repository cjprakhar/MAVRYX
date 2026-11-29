# Environment notes

* Python 3.12.10, Windows 11; `pip install -r requirements.txt`.
* **scikit-learn:** installed (1.9.0) but `import sklearn` fails with "DLL load failed ... blocked by an
  Application Control policy". The quantile forecaster is therefore a NumPy linear quantile regression
  (IRLS on the pinball loss, ridge 1e-3) - a documented deviation from the gradient-boosting plan. A
  linear model cannot capture non-linear structure; it is a limitation, not a tuned choice.
* **OR-Tools:** blocked by the same policy at the start of Day 2 (early development used networkx), loadable
  later. From Day 3 the solver backend is explicit: `CoordinatorConfig(backend="ortools"|"networkx")`, or the
  env var `MAVRYX_BACKEND`. Requesting an unavailable backend raises `BackendUnavailableError` (no silent
  fallback). Every episode records `solver_backend`, `solver_version`, `python_version`.
* Multiprocessing on Windows uses spawn; scripts need the `if __name__ == "__main__"` guard.
