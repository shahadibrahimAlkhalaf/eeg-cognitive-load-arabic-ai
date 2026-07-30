# Research Note — Foundational Prototype

## Working title

**EEG-Based Cognitive Load Classification as a Foundation for Neuroadaptive
Arabic-Language Interaction**

## Problem

Arabic AI systems generally adapt from explicit behavior such as answers,
clicks, and completion time. They do not directly incorporate non-invasive
neural signals when estimating cognitive demand during language interaction.

## Prototype objective

Develop and document a reproducible baseline that distinguishes resting EEG
from EEG recorded during a demanding mental-arithmetic condition.

## Research question

Can interpretable EEG spectral features support participant-independent
classification of rest versus a cognitively demanding task?

## Data

PhysioNet EEG During Mental Arithmetic Tasks v1.0.0.

## Labels

- Class 0: background/rest recording before task
- Class 1: recording during serial subtraction

These are **condition labels**, not validated clinical or educational diagnoses.

## Features

- Relative theta power: 4–8 Hz
- Relative alpha power: 8–13 Hz
- Relative beta power: 13–30 Hz
- Theta/alpha ratio
- Theta/beta ratio
- Signal RMS

## Evaluation

Use participant-grouped cross-validation. Epochs belonging to a participant
must not appear in both training and validation folds.

## Intended next study

Collect synchronized EEG and behavioral data while participants read matched
Arabic passages with experimentally varied difficulty. Include objective
comprehension questions and a subjective workload measure.

## Planned multimodal expansion

- eye tracking / pupillometry
- reading speed and regressions
- response time
- facial behavior
- voice features
- interaction logs

## Ethical boundary

The project estimates task-related patterns. It does not read thoughts,
determine private mental content, diagnose disease, or control decisions.
