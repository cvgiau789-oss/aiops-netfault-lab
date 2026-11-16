# Đóng băng engine và giao thức thí nghiệm

Thời điểm: 2026-11-16 14:14 UTC (2026-11-16, trước khi chạy tập test)
Model LLM: claude-sonnet-5-5 (Anthropic), tham số temperature không áp dụng (model từ chối); prompt_version prompt_v1; rules_version rules_v1.
Mức bằng chứng dùng: A (log) và C (log + show + probe). Không có SNMP.
Tập dev (18 lần) đã dùng để chỉnh rule, prompt, schema. Sau mốc này KHÔNG chỉnh rule, prompt, evidence builder, collector, catalog, lịch test. Mọi thay đổi sau là sai lệch phải ghi trong báo cáo.

SHA-256:
```
7d41bc916f10e2e5ceefb6c53062650f7519e13026effe5a7ef08af577152d6d  aiopslab/rules.py
996715ee8e084065ade77fbbbc69caa4ab6b65f4f5fddb04e009343065504e52  aiopslab/llm.py
3e5927ed1070063e8d84d2161601e5795e13173e40209c4b0f2ab675bd1d5cf0  aiopslab/evidence.py
adc2ba16e16b9c5805f8abf2f8520e4e4f4d37f19f90020aa2812b8d700ad1fe  aiopslab/collector.py
f865ed17426ce454e0f429bb3043907232af22ee5675571f0a82093c7206d632  aiopslab/catalog.yaml
a3f5af461350ab0ae7c7e17594c3c062acf7d3c28e3b770811b5b63117854c7a  aiopslab/injector.py
7b23b172ff3df25ae6d9d78d89272ca9fcfddb93745a422b97fb1e41cc209e40  aiopslab/evaluate.py
1940c245851d99f37175ee760346be806bfac286de4259936a8454c536ba9d0c  aiopslab/run_experiment.py
0ac3c9edf5af80c29babd439e76d493fe2262673fad430694a136eef2ceb50e9  docs/RUBRIC_AND_EXPERIMENT_PLAN.md
a0348ff799f5436ad8a747f82ead029ed3c2b27c5ea09fa898d06e156563dec4  data/schedule_test.csv
b6fa14150e384a722158b972d22b896f65d09bcbc52e5aec96afccc81d9dd0fb  data/schedule_ext.csv
```
