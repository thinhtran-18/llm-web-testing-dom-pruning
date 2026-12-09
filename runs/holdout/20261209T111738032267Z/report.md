# Báo cáo thực nghiệm Holdout độc lập — SauceDemo

- Tổng lượt chạy: **161**

## Tổng hợp chỉ số (step9-v1)

| Nhóm | Chế độ | Số lượt | TP | FP | FN_PASS | FN_UNCONCLUDED | TN_PASS | U_clean | Precision | Recall | F1 | FPR_all | FPR_decided | ExactType | Coverage | DOM Tokens | API Usage |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| llm | task_condition | 46 | 15 | 0 | 0 | 3 | 25 | 3 | 100.0% | 83.3% | 90.9% | 0.0% | 0.0% | 61.1% | 165/170 (97.1%) | 137949 | 127271 |
| llm | task_only | 46 | 2 | 0 | 0 | 16 | 1 | 27 | 100.0% | 11.1% | 20.0% | 0.0% | 0.0% | 11.1% | 74/162 (45.7%) | 118102 | 117940 |
| scripted | task_condition | 23 | 8 | 0 | 0 | 1 | 14 | 0 | 100.0% | 88.9% | 94.1% | 0.0% | 0.0% | 66.7% | 86/88 (97.7%) | 0 | None |
| scripted | task_only | 23 | 1 | 0 | 0 | 8 | 1 | 13 | 100.0% | 11.1% | 20.0% | 0.0% | 0.0% | 11.1% | 42/88 (47.7%) | 0 | None |
| verification | integration | 23 | 8 | 0 | 0 | 1 | 14 | 0 | 100.0% | 88.9% | 94.1% | 0.0% | 0.0% | 55.6% | 86/88 (97.7%) | 0 | None |

## Chi tiết từng lượt

| Nhóm | Ca | Biến thể | Chế độ | Lặp | Kỳ vọng | Verdict | Lý do | Hậu kiểm | DOM Tokens | Usage | Giây |
|---|---|---|---|---:|---|---|---|---|---:|---:|---:|
| verification | SD-01 | standard | integration | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 1.031 |
| verification | SD-02 | standard | integration | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.4534 |
| verification | SD-02 | problem | integration | 1 | ONR | ONR | conditions_mismatch | ONR | 0 | None | 10.0555 |
| verification | SD-02 | error | integration | 1 | ONR | ONR | conditions_mismatch | ONR | 0 | None | 10.0585 |
| verification | SD-03 | standard | integration | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.5055 |
| verification | SD-03 | problem | integration | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.5191 |
| verification | SD-04 | standard | integration | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.4216 |
| verification | SD-04 | problem | integration | 1 | ONR | ONR | conditions_mismatch | ONR | 0 | None | 10.0647 |
| verification | SD-04 | error | integration | 1 | ONR | ONR | conditions_mismatch | ONR | 0 | None | 10.0563 |
| verification | SD-05 | standard | integration | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.3368 |
| verification | SD-05 | problem | integration | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.3561 |
| verification | SD-06 | standard | integration | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.5509 |
| verification | SD-06 | problem | integration | 1 | NLE | ONR | conditions_mismatch | NLE | 0 | None | 20.058 |
| verification | SD-07 | standard | integration | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.3814 |
| verification | SD-07 | problem | integration | 1 | ONR | INCONCLUSIVE | agent_blocked | ONR | 0 | None | 10.0544 |
| verification | SD-08 | standard | integration | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 1.3625 |
| verification | SD-08 | problem | integration | 1 | ONR | NLE | wrong_stable_path | ONR | 0 | None | 1.3014 |
| verification | SD-09 | standard | integration | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.4048 |
| verification | SD-09 | problem | integration | 1 | ONR | ONR | conditions_mismatch | ONR | 0 | None | 10.0437 |
| verification | SD-09 | error | integration | 1 | ONR | NLE | wrong_stable_path | ONR | 0 | None | 0.3553 |
| verification | SD-10 | standard | integration | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.5569 |
| verification | SD-10 | performance_glitch | integration | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 5.5809 |
| verification | SD-11 | standard | integration | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 1.0529 |
| scripted | SD-01 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_evidence | PASS | 0 | None | 20.518 |
| scripted | SD-01 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 1.0406 |
| scripted | SD-02 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.3991 |
| scripted | SD-02 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_before | PASS | 0 | None | 10.053 |
| scripted | SD-02 | problem | task_only | 1 | ONR | INCONCLUSIVE | missing_before | ONR | 0 | None | 10.0593 |
| scripted | SD-02 | problem | task_condition | 1 | ONR | ONR | conditions_mismatch | ONR | 0 | None | 10.0576 |
| scripted | SD-02 | error | task_condition | 1 | ONR | ONR | conditions_mismatch | ONR | 0 | None | 10.0602 |
| scripted | SD-02 | error | task_only | 1 | ONR | INCONCLUSIVE | missing_before | ONR | 0 | None | 10.0555 |
| scripted | SD-03 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_before | PASS | 0 | None | 10.0583 |
| scripted | SD-03 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.4402 |
| scripted | SD-03 | problem | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.4451 |
| scripted | SD-03 | problem | task_only | 1 | PASS | INCONCLUSIVE | missing_before | PASS | 0 | None | 10.0505 |
| scripted | SD-04 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_before | PASS | 0 | None | 10.0527 |
| scripted | SD-04 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.4119 |
| scripted | SD-04 | problem | task_condition | 1 | ONR | ONR | conditions_mismatch | ONR | 0 | None | 10.095 |
| scripted | SD-04 | problem | task_only | 1 | ONR | INCONCLUSIVE | missing_before | ONR | 0 | None | 10.0531 |
| scripted | SD-04 | error | task_only | 1 | ONR | INCONCLUSIVE | missing_before | ONR | 0 | None | 10.075 |
| scripted | SD-04 | error | task_condition | 1 | ONR | ONR | conditions_mismatch | ONR | 0 | None | 10.07 |
| scripted | SD-05 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.3646 |
| scripted | SD-05 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_before | PASS | 0 | None | 10.0482 |
| scripted | SD-05 | problem | task_only | 1 | PASS | INCONCLUSIVE | missing_before | PASS | 0 | None | 10.0486 |
| scripted | SD-05 | problem | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.3555 |
| scripted | SD-06 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.4342 |
| scripted | SD-06 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_evidence | PASS | 0 | None | 20.0578 |
| scripted | SD-06 | problem | task_only | 1 | NLE | INCONCLUSIVE | agent_blocked | NLE | 0 | None | 20.0561 |
| scripted | SD-06 | problem | task_condition | 1 | NLE | INCONCLUSIVE | agent_blocked | NLE | 0 | None | 20.0566 |
| scripted | SD-07 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.4041 |
| scripted | SD-07 | standard | task_only | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.3857 |
| scripted | SD-07 | problem | task_only | 1 | ONR | ONR | conditions_mismatch | ONR | 0 | None | 10.0515 |
| scripted | SD-07 | problem | task_condition | 1 | ONR | ONR | conditions_mismatch | ONR | 0 | None | 10.0502 |
| scripted | SD-08 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 1.3842 |
| scripted | SD-08 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_evidence | PASS | 0 | None | 21.0061 |
| scripted | SD-08 | problem | task_only | 1 | ONR | INCONCLUSIVE | missing_evidence | ONR | 0 | None | 21.0557 |
| scripted | SD-08 | problem | task_condition | 1 | ONR | NLE | wrong_stable_path | ONR | 0 | None | 1.2697 |
| scripted | SD-09 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.5485 |
| scripted | SD-09 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_before | PASS | 0 | None | 10.0491 |
| scripted | SD-09 | problem | task_only | 1 | ONR | INCONCLUSIVE | missing_before | ONR | 0 | None | 10.0483 |
| scripted | SD-09 | problem | task_condition | 1 | ONR | ONR | conditions_mismatch | ONR | 0 | None | 10.0421 |
| scripted | SD-09 | error | task_condition | 1 | ONR | NLE | wrong_stable_path | ONR | 0 | None | 0.3529 |
| scripted | SD-09 | error | task_only | 1 | ONR | INCONCLUSIVE | missing_before | ONR | 0 | None | 10.0443 |
| scripted | SD-10 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_evidence | PASS | 0 | None | 15.0372 |
| scripted | SD-10 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 0.5715 |
| scripted | SD-10 | performance_glitch | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 5.5796 |
| scripted | SD-10 | performance_glitch | task_only | 1 | PASS | INCONCLUSIVE | missing_evidence | PASS | 0 | None | 15.0426 |
| scripted | SD-11 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_evidence | PASS | 0 | None | 20.7715 |
| scripted | SD-11 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 0 | None | 1.0436 |
| llm | SD-01 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_evidence | PASS | 3530 | 2654 | 24.1614 |
| llm | SD-01 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 2598 | 2862 | 4.475 |
| llm | SD-02 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 4019 | 2904 | 1.7822 |
| llm | SD-02 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_before | PASS | 3485 | 2623 | 11.1236 |
| llm | SD-02 | problem | task_only | 1 | ONR | INCONCLUSIVE | missing_before | ONR | 3496 | 2627 | 11.4021 |
| llm | SD-02 | problem | task_condition | 1 | ONR | ONR | conditions_mismatch | ONR | 4026 | 2903 | 11.4554 |
| llm | SD-02 | error | task_condition | 1 | ONR | ONR | conditions_mismatch | ONR | 4017 | 2880 | 11.7988 |
| llm | SD-02 | error | task_only | 1 | ONR | INCONCLUSIVE | api_error | ONR | 1885 | None | 1.8481 |
| llm | SD-03 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_before | PASS | 3473 | 4858 | 12.9337 |
| llm | SD-03 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 4015 | 2842 | 1.5192 |
| llm | SD-03 | problem | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 4008 | 2833 | 1.6607 |
| llm | SD-03 | problem | task_only | 1 | PASS | INCONCLUSIVE | api_error | ONR | 1884 | None | 1.2212 |
| llm | SD-04 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_before | PASS | 3473 | 2615 | 11.3744 |
| llm | SD-04 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 4003 | 2874 | 5.1289 |
| llm | SD-04 | problem | task_condition | 1 | ONR | ONR | conditions_mismatch | ONR | 4018 | 2891 | 11.419 |
| llm | SD-04 | problem | task_only | 1 | ONR | INCONCLUSIVE | missing_before | ONR | 3472 | 2617 | 11.4484 |
| llm | SD-04 | error | task_only | 1 | ONR | INCONCLUSIVE | missing_before | ONR | 3467 | 2602 | 11.4993 |
| llm | SD-04 | error | task_condition | 1 | ONR | ONR | conditions_mismatch | ONR | 4009 | 2891 | 11.7773 |
| llm | SD-05 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 2514 | 2304 | 1.8769 |
| llm | SD-05 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_before | PASS | 1992 | 3422 | 12.577 |
| llm | SD-05 | problem | task_only | 1 | PASS | INCONCLUSIVE | missing_before | PASS | 1993 | 4014 | 12.4683 |
| llm | SD-05 | problem | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 2527 | 2268 | 1.5638 |
| llm | SD-06 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 2374 | 2622 | 1.6367 |
| llm | SD-06 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_evidence | PASS | 2224 | 2549 | 21.3956 |
| llm | SD-06 | problem | task_only | 1 | NLE | INCONCLUSIVE | missing_evidence | NLE | 2155 | 2558 | 21.4542 |
| llm | SD-06 | problem | task_condition | 1 | NLE | ONR | conditions_mismatch | NLE | 2382 | 2629 | 21.5661 |
| llm | SD-07 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 3518 | 2595 | 2.2042 |
| llm | SD-07 | standard | task_only | 1 | PASS | INCONCLUSIVE | api_error | ONR | 1898 | None | 1.0272 |
| llm | SD-07 | problem | task_only | 1 | ONR | ONR | conditions_mismatch | ONR | 3522 | 2601 | 11.6719 |
| llm | SD-07 | problem | task_condition | 1 | ONR | ONR | conditions_mismatch | ONR | 3522 | 2596 | 11.4303 |
| llm | SD-08 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 2890 | 5524 | 6.7696 |
| llm | SD-08 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_evidence | PASS | 2231 | 5233 | 26.0836 |
| llm | SD-08 | problem | task_only | 1 | ONR | INCONCLUSIVE | api_error | ONR | 2286 | 5178 | 6.7075 |
| llm | SD-08 | problem | task_condition | 1 | ONR | INCONCLUSIVE | api_error | ONR | 2686 | 5542 | 6.8975 |
| llm | SD-09 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 1691 | 1734 | 1.6399 |
| llm | SD-09 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_before | PASS | 916 | 1384 | 11.375 |
| llm | SD-09 | problem | task_only | 1 | ONR | INCONCLUSIVE | missing_before | ONR | 924 | 1389 | 11.3112 |
| llm | SD-09 | problem | task_condition | 1 | ONR | ONR | conditions_mismatch | ONR | 1699 | 1746 | 11.5606 |
| llm | SD-09 | error | task_condition | 1 | ONR | NLE | wrong_stable_path | ONR | 1673 | 1723 | 1.9732 |
| llm | SD-09 | error | task_only | 1 | ONR | INCONCLUSIVE | missing_before | ONR | 979 | 1382 | 11.5662 |
| llm | SD-10 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_evidence | PASS | 2650 | 1592 | 16.3388 |
| llm | SD-10 | standard | task_condition | 1 | PASS | INCONCLUSIVE | api_error | NLE | 992 | None | 0.8913 |
| llm | SD-10 | performance_glitch | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 4035 | 1678 | 7.2232 |
| llm | SD-10 | performance_glitch | task_only | 1 | PASS | INCONCLUSIVE | missing_evidence | PASS | 3304 | 1591 | 16.5162 |
| llm | SD-11 | standard | task_only | 1 | PASS | INCONCLUSIVE | missing_evidence | PASS | 2189 | 5470 | 25.9507 |
| llm | SD-11 | standard | task_condition | 1 | PASS | PASS | all_steps_passed | PASS | 2522 | 4095 | 4.7783 |
| llm | SD-01 | standard | task_condition | 2 | PASS | INCONCLUSIVE | api_error | NLE | 348 | 854 | 3.0437 |
| llm | SD-01 | standard | task_only | 2 | PASS | INCONCLUSIVE | missing_evidence | PASS | 3530 | 5018 | 24.6159 |
| llm | SD-02 | standard | task_only | 2 | PASS | INCONCLUSIVE | missing_before | PASS | 3485 | 2633 | 11.4741 |
| llm | SD-02 | standard | task_condition | 2 | PASS | PASS | all_steps_passed | PASS | 4019 | 2904 | 1.8843 |
| llm | SD-02 | problem | task_condition | 2 | ONR | ONR | conditions_mismatch | ONR | 4038 | 2908 | 11.3449 |
| llm | SD-02 | problem | task_only | 2 | ONR | INCONCLUSIVE | missing_before | ONR | 3496 | 4994 | 18.0225 |
| llm | SD-02 | error | task_only | 2 | ONR | INCONCLUSIVE | observation_timeout | ONR | 3491 | 2629 | 11.2674 |
| llm | SD-02 | error | task_condition | 2 | ONR | ONR | conditions_mismatch | ONR | 4013 | 2868 | 11.5535 |
| llm | SD-03 | standard | task_condition | 2 | PASS | INCONCLUSIVE | api_error | ONR | 2146 | None | 1.012 |
| llm | SD-03 | standard | task_only | 2 | PASS | INCONCLUSIVE | missing_before | PASS | 3473 | 2565 | 11.5102 |
| llm | SD-03 | problem | task_only | 2 | PASS | INCONCLUSIVE | missing_before | PASS | 3478 | 2572 | 11.4128 |
| llm | SD-03 | problem | task_condition | 2 | PASS | PASS | all_steps_passed | PASS | 4024 | 2842 | 2.1331 |
| llm | SD-04 | standard | task_condition | 2 | PASS | PASS | all_steps_passed | PASS | 4007 | 2866 | 1.8158 |
| llm | SD-04 | standard | task_only | 2 | PASS | INCONCLUSIVE | missing_before | PASS | 3473 | 2608 | 11.4185 |
| llm | SD-04 | problem | task_only | 2 | ONR | INCONCLUSIVE | missing_before | ONR | 3472 | 2607 | 11.4369 |
| llm | SD-04 | problem | task_condition | 2 | ONR | INCONCLUSIVE | observation_timeout | ONR | 4022 | 2901 | 11.7041 |
| llm | SD-04 | error | task_condition | 2 | ONR | ONR | conditions_mismatch | ONR | 3997 | 2867 | 11.4538 |
| llm | SD-04 | error | task_only | 2 | ONR | INCONCLUSIVE | missing_before | ONR | 3467 | 2612 | 12.0223 |
| llm | SD-05 | standard | task_only | 2 | PASS | INCONCLUSIVE | missing_before | PASS | 1988 | 2007 | 11.4397 |
| llm | SD-05 | standard | task_condition | 2 | PASS | PASS | all_steps_passed | PASS | 2562 | 2283 | 2.206 |
| llm | SD-05 | problem | task_condition | 2 | PASS | PASS | all_steps_passed | PASS | 2559 | 2297 | 2.1496 |
| llm | SD-05 | problem | task_only | 2 | PASS | INCONCLUSIVE | missing_before | PASS | 1993 | 1994 | 11.2779 |
| llm | SD-06 | standard | task_only | 2 | PASS | INCONCLUSIVE | missing_evidence | PASS | 2224 | 2550 | 21.8487 |
| llm | SD-06 | standard | task_condition | 2 | PASS | PASS | all_steps_passed | PASS | 2374 | 2628 | 2.382 |
| llm | SD-06 | problem | task_condition | 2 | NLE | ONR | conditions_mismatch | NLE | 2382 | 2629 | 21.332 |
| llm | SD-06 | problem | task_only | 2 | NLE | INCONCLUSIVE | missing_evidence | NLE | 2155 | 2548 | 21.4883 |
| llm | SD-07 | standard | task_only | 2 | PASS | PASS | all_steps_passed | PASS | 3518 | 2591 | 1.8362 |
| llm | SD-07 | standard | task_condition | 2 | PASS | PASS | all_steps_passed | PASS | 3518 | 2592 | 1.9404 |
| llm | SD-07 | problem | task_condition | 2 | ONR | ONR | conditions_mismatch | ONR | 3522 | 2603 | 11.4942 |
| llm | SD-07 | problem | task_only | 2 | ONR | ONR | conditions_mismatch | ONR | 3522 | 2610 | 11.8703 |
| llm | SD-08 | standard | task_only | 2 | PASS | INCONCLUSIVE | api_error | ONR | 1888 | 3875 | 5.7431 |
| llm | SD-08 | standard | task_condition | 2 | PASS | PASS | all_steps_passed | PASS | 2906 | 5510 | 6.395 |
| llm | SD-08 | problem | task_condition | 2 | ONR | INCONCLUSIVE | rate_limited | ONR | 4117 | 10142 | 10.045 |
| llm | SD-08 | problem | task_only | 2 | ONR | INCONCLUSIVE | rate_limited | ONR | 1095 | 1393 | 1.757 |
| llm | SD-09 | standard | task_only | 2 | PASS | INCONCLUSIVE | missing_before | PASS | 916 | 1383 | 11.3247 |
| llm | SD-09 | standard | task_condition | 2 | PASS | PASS | all_steps_passed | PASS | 1687 | 1741 | 1.8518 |
| llm | SD-09 | problem | task_condition | 2 | ONR | ONR | conditions_mismatch | ONR | 1683 | 1739 | 11.096 |
| llm | SD-09 | problem | task_only | 2 | ONR | INCONCLUSIVE | missing_before | ONR | 924 | 1387 | 11.8137 |
| llm | SD-09 | error | task_only | 2 | ONR | INCONCLUSIVE | missing_before | ONR | 979 | 1374 | 11.3242 |
| llm | SD-09 | error | task_condition | 2 | ONR | NLE | wrong_stable_path | ONR | 1677 | 1734 | 1.6933 |
| llm | SD-10 | standard | task_condition | 2 | PASS | PASS | all_steps_passed | PASS | 3070 | 1673 | 1.7578 |
| llm | SD-10 | standard | task_only | 2 | PASS | INCONCLUSIVE | missing_evidence | PASS | 2634 | 1586 | 16.2385 |
| llm | SD-10 | performance_glitch | task_only | 2 | PASS | INCONCLUSIVE | missing_evidence | PASS | 3284 | 1597 | 20.5068 |
| llm | SD-10 | performance_glitch | task_condition | 2 | PASS | PASS | all_steps_passed | PASS | 3034 | 1661 | 7.1192 |
| llm | SD-11 | standard | task_condition | 2 | PASS | PASS | all_steps_passed | PASS | 2506 | 4093 | 9.7081 |
| llm | SD-11 | standard | task_only | 2 | PASS | INCONCLUSIVE | missing_evidence | PASS | 2189 | 3848 | 24.964 |
