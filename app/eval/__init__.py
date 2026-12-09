"""Evaluation harness: metrics and scoring for grounded vs. baseline answers.

The metric functions here are pure (no LLM, no I/O) so they are fully unit
testable; the live runner in ``scripts/evaluate.py`` wires them to real
documents and a local Ollama model.
"""
