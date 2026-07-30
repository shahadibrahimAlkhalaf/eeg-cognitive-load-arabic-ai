# Next Phase: Ethical Arabic Reading Study

## Purpose

Extend the foundational rest-versus-arithmetic prototype into a new,
ethically approved within-participant study of cognitive load and Arabic
language comprehension. The new study must not reuse the prototype labels as
proxies for reading comprehension.

## Research design

Recruit adult Arabic readers through an approved protocol with informed
consent, a clear right to withdraw, fair compensation, and documented data
retention and deletion rules. Determine sample size with an a priori power
analysis and preregister hypotheses, exclusions, preprocessing, and analysis.

Each participant reads multiple easy and difficult Arabic passages. Passages
should be piloted and matched across conditions for topic, length, genre,
familiarity, emotional content, typography, and presentation. Randomize or
counterbalance passage order to reduce learning, fatigue, and order effects.

For every passage collect:

- answers to comprehension questions and objective accuracy;
- reading and response time;
- a brief subjective workload rating (for example, selected NASA-TLX items);
- synchronized EEG with event markers;
- optional eye tracking/pupillometry;
- optional facial and voice signals, only with separate explicit consent.

Include rest baselines and adequate breaks. Record relevant covariates such as
Arabic proficiency, dialect/language background, vision correction, sleep, and
task familiarity without collecting unnecessary identifiers.

## Synchronization and quality

Use a shared clock or validated synchronization layer for stimulus onset,
question onset, responses, EEG, and optional modalities. Log acquisition
quality without viewing or retaining more personal data than necessary.
Predefine channel-quality, artifact, trial, and participant exclusion rules.

## Analysis

Treat passage difficulty, comprehension, response time, subjective workload,
and physiology as related but distinct measurements. Use participant-grouped
or leave-one-participant-out evaluation and keep any hyperparameter tuning
inside grouped training folds. Report participant-level uncertainty and
compare against behavioral-only and simple EEG baselines.

Potential analyses include mixed-effects models for confirmatory inference and
participant-independent classifiers for prediction. Control passage identity
as well as participant identity so a model cannot merely memorize a text.
Assess calibration, subgroup performance, missingness, and sensitivity to
artifact handling.

## Privacy, ethics, and governance

EEG and face/voice recordings are sensitive. Use coded participant IDs,
encrypted access-controlled storage, minimum necessary collection, and a
separate key file. Never place raw personal data in Git. Specify who can access
each modality, how long it is retained, whether sharing is allowed, and how
withdrawal propagates to derived data.

Avoid claims of thought-reading, intent detection, diagnosis, or universal
Arabic-reader performance. Neuroadaptive behavior should support the user,
remain transparent and reversible, and never manipulate access, grading,
employment, or other consequential decisions. Obtain new ethics review before
material protocol or modality changes.

## Deliverables

1. Preregistered protocol and analysis plan.
2. Piloted and licensed Arabic passage/question set.
3. Data dictionary, synchronization specification, and consent materials.
4. De-identified analysis dataset with provenance and quality flags.
5. Leakage-safe behavioral, EEG, and multimodal baselines.
6. Model cards and a limitations/ethics report.
