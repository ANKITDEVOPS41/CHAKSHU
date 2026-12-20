"""Ablation changes only the hidden-occupancy policy."""
from backend.core.conflict_engine import Engine


class NoUnknown(Engine):
    def __init__(self):
        super().__init__(model_unknown=False)
