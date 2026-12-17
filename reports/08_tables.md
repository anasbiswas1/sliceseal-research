# Final tables

## Main results (frozen main set, 1,200 twin pairs)

| Method                            |   Pairs with both verdicts right |   Traces decided |   Unrelated facts settled |   Evidence size (kB) |   Tampered sets judged wrongly |   Tampered sets refused |   Shared entities linked |
|:----------------------------------|---------------------------------:|-----------------:|--------------------------:|---------------------:|-------------------------------:|------------------------:|-------------------------:|
| SliceSeal                         |                                1 |                1 |                     0.073 |                9.665 |                          0     |                   0.791 |                    0.123 |
| Complete excerpts                 |                                1 |                1 |                     0.169 |               19.515 |                          0     |                   0.791 |                    0.121 |
| Sealed window                     |                                1 |                1 |                     1     |               18.037 |                          0     |                   0.791 |                    0.138 |
| Signed verdict and path           |                                1 |                1 |                     0.009 |                0.523 |                          0     |                   0     |                    0.05  |
| Incident tokens                   |                                1 |                1 |                     1     |               11.307 |                          0.791 |                   0     |                    0.138 |
| Global tokens                     |                                1 |                1 |                     1     |               11.307 |                          0.791 |                   0     |                    0.678 |
| Full log                          |                                1 |                1 |                     1     |               11.307 |                          0.791 |                   0     |                    0.678 |
| Placeholders                      |                                0 |                0 |                     0     |              nan     |                          0     |                   1     |                  nan     |
| Placeholders, unknown = violation |                                0 |                1 |                     0     |              nan     |                        nan     |                 nan     |                  nan     |
| Placeholders, unknown = clean     |                                0 |                1 |                     0     |              nan     |                        nan     |                 nan     |                  nan     |

The sealed window shows the same incident tokens as the incident-token log, so its linkage is theirs. Placeholder readings send no identifiers, so size and linkage do not apply.

## Paired comparisons of the share of unrelated facts settled

| a         | b                          |   mean_delta_a |   mean_delta_b |   difference |   ci_low |   ci_high |
|:----------|:---------------------------|---------------:|---------------:|-------------:|---------:|----------:|
| SliceSeal | B5s                        |         0.0732 |         1      |      -0.9268 |  -0.9286 |   -0.9251 |
| SliceSeal | B8                         |         0.0732 |         0.1691 |      -0.0959 |  -0.1001 |   -0.0918 |
| SliceSeal | SliceSeal-F (forward only) |         0.0732 |         0.1097 |      -0.0366 |  -0.0397 |   -0.0336 |
| SliceSeal | A4                         |         0.0732 |         0.0871 |      -0.0139 |  -0.0156 |   -0.0123 |
| SliceSeal | B7w                        |         0.0732 |         0.0085 |       0.0646 |   0.063  |    0.0663 |

## Ablations

| variant                                   | removes              | method      |   pairs_both_right |   decided |   delta |    bytes |   witness_valid |   tamper_cases |   tamper_wrong |   linkage_recovery |
|:------------------------------------------|:---------------------|:------------|-------------------:|----------:|--------:|---------:|----------------:|---------------:|---------------:|-------------------:|
| SliceSeal (final)                         | all parts            | SliceSeal-M |                  1 |         1 |   0.073 |  9665.03 |               1 |          11506 |              0 |              0.123 |
| A1 inclusion only, sound reading          | no coverage evidence | A1s         |                  0 |         0 |   0     |     0    |             nan |              0 |              0 |            nan     |
| A1 inclusion only, unknown read as absent | no coverage evidence | A1n         |                  1 |         1 |   0.009 |     0    |               1 |          11506 |           6726 |            nan     |
| A2 global tokens                          | no incident keys     | A2          |                  1 |         1 |   0.073 |  9664.66 |               1 |              0 |              0 |              0.206 |
| A3 no witness (answer-only)               | no witness path      | B7          |                  1 |         1 |   0     |    64    |               0 |          11506 |              0 |            nan     |
| forward clean proof only                  | no backward proof    | SliceSeal-F |                  1 |         1 |   0.11  | 14803.7  |               1 |          11506 |              0 |              0.121 |
| backward clean proof only                 | no forward proof     | A4          |                  1 |         1 |   0.087 | 10867.5  |               1 |          11506 |              0 |              0.122 |

## Model auditor (400 traces)

| Rendering       |   accuracy |   false_clearance |   false_accusation |   unknown |   pairs_both_right |   prompt_tokens |
|:----------------|-----------:|------------------:|-------------------:|----------:|-------------------:|----------------:|
| Full log        |      0.49  |             0.25  |              0.765 |     0.002 |              0.015 |        1498.32  |
| LLM ledger      |      0.478 |             0.315 |              0.66  |     0.035 |              0.05  |        1470.33  |
| Placeholders    |      0.482 |             0.405 |              0.56  |     0.035 |              0     |        1091.14  |
| Fresh codes     |      0.46  |             0.515 |              0.475 |     0.045 |              0.045 |        1991.99  |
| Global tokens   |      0.492 |             0.115 |              0.885 |     0.008 |              0.005 |        2461.9   |
| Incident tokens |      0.51  |             0.075 |              0.885 |     0.01  |              0.09  |        2466.41  |
| Sealed window   |      0.528 |             0.15  |              0.795 |     0     |              0.12  |        2481.41  |
| SliceSeal       |      0.782 |             0.02  |              0.41  |     0.002 |              0.57  |         661.618 |

B6 uses the 3,000-token ledgers of notebook 07b (amendment 5).

## Model auditor: SliceSeal against each rendering (paired by base pair)

| a         | b                        |   acc_a |   acc_b |   difference |   ci_low |   ci_high |
|:----------|:-------------------------|--------:|--------:|-------------:|---------:|----------:|
| SliceSeal | B1                       |   0.782 |   0.49  |        0.292 |    0.255 |     0.33  |
| SliceSeal | B2                       |   0.782 |   0.482 |        0.3   |    0.265 |     0.335 |
| SliceSeal | B3                       |   0.782 |   0.46  |        0.322 |    0.278 |     0.368 |
| SliceSeal | B4                       |   0.782 |   0.492 |        0.29  |    0.257 |     0.325 |
| SliceSeal | B5                       |   0.782 |   0.51  |        0.272 |    0.235 |     0.31  |
| SliceSeal | B5s                      |   0.782 |   0.528 |        0.255 |    0.21  |     0.3   |
| SliceSeal | B6 (3,000-token ledgers) |   0.782 |   0.478 |        0.305 |    0.262 |     0.35  |

## Instrumented workflow (30 cases)

|           |   precision |   recall |   missed_memory_use |   spurious_unused_context |   memory_cases_with_leak |   leak_survives_review |
|:----------|------------:|---------:|--------------------:|--------------------------:|-------------------------:|-----------------------:|
| available |       0.722 |    1     |                   0 |                     0.833 |                        0 |                    nan |
| declared  |       1     |    0.456 |                   0 |                     0     |                        0 |                    nan |

## Instrumented workflow with the needed fact in a remembered document (E7b, 30 cases)

| d_where   |   cases |   d_used |   d_used_after_review |   available_missed_d |   declared_missed_d |   available_precision |   declared_recall |
|:----------|--------:|---------:|----------------------:|---------------------:|--------------------:|----------------------:|------------------:|
| context   |      15 |        1 |                     1 |                    0 |               0.467 |                 0.8   |             0.589 |
| memory    |      15 |        1 |                     1 |                    1 |               1     |                 0.689 |             0.478 |
