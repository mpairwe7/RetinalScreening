# Model Artifacts

This directory holds runtime resources for the backend.

## Layout

| File                                              | Purpose                                      |
|---------------------------------------------------|----------------------------------------------|
| `best_model.pth`                                  | **Primary checkpoint** loaded by the backend. Drop your trained `SceneGraphTransformer` weights here. *(Not committed — see Git LFS.)* |
| `best_model_mobile.pth`                           | Mobile/quantized variant (placeholder)       |
| `model_graphclip_rank1.pth`                       | GraphCLIP variant (placeholder)              |
| `model_visual_language_gnn_rank2.pth`             | Visual-Language GNN variant (placeholder)    |
| `model_metadata.json`                             | Class names, performance metrics, preprocessing spec |
| `model_*_metadata.json`                           | Per-variant metadata                         |

`*.pth` files are tracked via **Git LFS** (see `../.gitattributes`).

## How the backend finds them

The backend reads `MODEL_PATH` from `backend/.env`:

```env
MODEL_PATH=../models/best_model.pth
```

If the file is missing, the API auto-engages **demo mode** (deterministic stub
probabilities) so the frontend can be developed end-to-end without weights.

## Checkpoint formats supported

The `InferenceService` accepts any of:

1. A `state_dict` wrapped in a dict — e.g. `{"model_state_dict": {...}}` —
   in which case `SceneGraphTransformer` is instantiated with the project's
   default hyperparameters and the weights are loaded.
2. A full `nn.Module` saved with `torch.save(model, path)`.
3. A dict with key `"model"` holding the full module.

Default architecture hyperparameters used when reconstructing from a
`state_dict` are defined in `backend/app/services/inference.py`:

```
num_classes=45  num_regions=12   hidden_dim=384
num_layers=2    num_heads=4      num_ensemble_branches=3
```

## Disease catalog

The 45-class taxonomy is encoded in `backend/app/services/disease_catalog.py`
and exposed via `GET /api/v1/diseases`. **Order must match the model output
dimension** — do not reorder classes without retraining.
