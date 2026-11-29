# Engine commits read for i274

Read: `git log --no-merges b12f71c4..HEAD -- plugins/tempergraph` (675 commits), in groups by area (`engine/src` by package folder, the CLI, the store, the data files, the skills, `bin/`, the hooks, the documents), with `git diff --stat` of `engine/src`, `skills`, `bin`, `hooks` and `.claude-plugin` over the range, and the diffs of `cli/`, `contracts.py`, `model/`, `constants.py`, `store/layout.py`, `data/` and `hooks/hooks.json`. Entries are in `engine/src/tempergraph/data/changelog/0.3.0.json` (`E0.3.0-<n>`).

Each line below is one commit: its short id, its area, and either the entry it gave or the reason it needs none. The commits are in the order `git log` prints them. A run's commits (`feat(temperspec): code|phase for <task>`) are placed with the entry the task's change gave, read from the task's diff stat and the CLI, contracts and model diffs; a run-step commit (`docs(temperspec): triage|discovery|discovery_short|plan|expand|independent_review for <task>`) carries only the run's task notes, plans and specs under `docs/` and gives no entry.

Reasons used for "no entry":

- `step doc`: a run-step commit; documents only
- `run internal`: a run's code that changed only the monitor, the temperspec package, tests or internals; no surface a workflow, operator or integration acts on
- `docs`: specs, plans, research, decision records, live-check records and renames of documents only
- `internal fix`: a fix, test, style or type change with no documented surface changed

## Commits

```text
4e8258f4 run-phase i274 | no entry: run internal (this task's own change)
8cc428f9 run-phase i274 | no entry: run internal (this task's own change)
f33dd3fe run-phase i274 | no entry: run internal (this task's own change)
173537ae run-phase i274 | no entry: run internal (this task's own change)
aec70fa1 run-step i274 | no entry: step doc
2eeaf941 run-step i274 | no entry: step doc
a1bbe8a5 test | no entry: internal fix (tests only)
a0fa9a62 run-code i275 | E0.3.0-12
75d0f5c8 run-step i275 | no entry: step doc
3a6e4193 run-code i189a | E0.3.0-12
60ec6675 run-step i270 | no entry: step doc
171525f3 run-code i270 | E0.3.0-12
2e011c3c run-phase i270 | E0.3.0-12
1c57f8f5 run-phase i270 | E0.3.0-12
ed6ba008 run-phase i270 | E0.3.0-12
86486bef run-phase i270 | E0.3.0-12
57e6ca36 run-phase i270 | E0.3.0-12
f1e0e76b run-step i270 | no entry: step doc
b65c1755 run-step i270 | no entry: step doc
859c00d1 run-step i270 | no entry: step doc
56a4a163 run-code i189a | E0.3.0-12
0c3c905f run-step i270 | no entry: step doc
22fcd30c run-code i189a | E0.3.0-12
a8b9f2bd run-step i270 | no entry: step doc
bf1a215c run-step i270 | no entry: step doc
4ac0f99f run-step i270 | no entry: step doc
6c153f7d run-step i189a | no entry: step doc
035116d4 run-step i196b | no entry: step doc
b8e87d46 run-code i196b | no entry: run internal (monitor and run facts)
bc38b408 run-phase i196b | no entry: run internal
32c4449b run-phase i196b | no entry: run internal
c9990ded run-phase i196b | no entry: run internal
f4da59a4 run-phase i196b | no entry: run internal
61ac932f run-phase i196b | no entry: run internal
e33ed87e run-phase i196b | no entry: run internal
0902fbc0 run-step i196b | no entry: step doc
38f9676c run-step i196b | no entry: step doc
17dd38ca run-step i196b | no entry: step doc
31e45209 run-code i189a | E0.3.0-12
5d8e7713 run-step i196b | no entry: step doc
e2c4c088 run-step i189a | no entry: step doc
34bb5806 run-code i189a | E0.3.0-12
79b09845 run-step i196b | no entry: step doc
52498d81 run-step i196b | no entry: step doc
ef82dfa1 run-step i189a | no entry: step doc
4b836a58 run-code i255 | no entry: run internal
5917fc0e test | no entry: internal fix (tests only)
4eef6060 run-code i255 | no entry: run internal
7b2f58b0 docs | no entry: docs (EXI-B30 spec form)
0644e448 run-code i208 | no entry: run internal
1df479f1 docs | no entry: docs (research note)
a49d0e23 engine fix | no entry: internal fix (MIG-B15 key check skips cleared units)
4bd55c14 engine feat | E0.3.0-10
fff4e4f1 run-phase i255 | no entry: run internal
44c69166 run-phase i255 | no entry: run internal
10033615 run-phase i255 | no entry: run internal
af3b69fe run-phase i255 | no entry: run internal
c3175870 run-phase i208 | no entry: run internal
1d7b4cdc run-phase i208 | no entry: run internal
bb261342 run-phase i208 | no entry: run internal
af591046 run-phase i208 | no entry: run internal
d4716e91 run-phase i208 | no entry: run internal
a1dda7e6 run-phase i255 | no entry: run internal
08b1a043 run-phase i255 | no entry: run internal
b3b700eb run-phase i208 | no entry: run internal
e3c6d850 run-phase i208 | no entry: run internal
67645d8d run-step i255 | no entry: step doc
3e8267b0 run-step i208 | no entry: step doc
bcb04bf0 style | no entry: internal fix (import sort in tests)
6b68e7b2 cli skills | E0.3.0-13
0a6727e0 run-step i196 | no entry: step doc
bfd91db0 run-step i196 | no entry: step doc
c2ab905e run-code i196 | E0.3.0-8
f99bff7a run-code i196 | E0.3.0-8
219ae82e run-step i196 | no entry: step doc
71f0d85a run-phase i204 | no entry: run internal
7272523a run-phase i204 | no entry: run internal
e6d25a3b run-phase i204 | no entry: run internal
260cd07c run-phase i204 | no entry: run internal
bd257cab run-phase i204 | no entry: run internal
5c712bec run-code i206 | no entry: run internal
7e3459b4 run-code i196 | E0.3.0-8
b4387d94 run-phase i206 | no entry: run internal
42f558fd run-code i196 | E0.3.0-8
b629d06c run-phase i206 | no entry: run internal
928b00a7 run-phase i206 | no entry: run internal
5ccac65d run-step i206 | no entry: step doc
67fd3de5 run-phase i204 | no entry: run internal
1814dbb2 run-phase i204 | no entry: run internal
d54f2b31 run-phase i204 | no entry: run internal
63c01e7e run-phase i196 | E0.3.0-8
0c1d4bfe run-phase i204 | no entry: run internal
6ceaac61 run-phase i196 | E0.3.0-8
45fe5a71 run-phase i196 | E0.3.0-8
04c84f25 run-phase i204 | no entry: run internal
a8cee016 run-phase i196 | E0.3.0-8
9abab7c9 run-phase i196 | E0.3.0-8
02d8bf56 run-step i196 | no entry: step doc
2662c325 run-step i196 | no entry: step doc
5d6dce42 run-step i204 | no entry: step doc
e33b8848 run-step i196 | no entry: step doc
8918bd3c run-step i196 | no entry: step doc
676094b4 docs | no entry: docs (spec sentences split)
5067171d engine fix | E0.3.0-4
2c4e572c docs | no entry: docs (spec sentences split)
a8fcd2bf docs | no entry: docs (Does not own)
7763823d run-step i196 | no entry: step doc
84ce2e4b monitor | no entry: run internal (monitor's own notes)
9ac36937 cli graph | E0.3.0-14
f653bb3d cli status | E0.3.0-15
64fd7195 store prune | E0.3.0-15
e2b8582a cli stats store | E0.3.0-15
790bd25c docs | no entry: docs (Depends on lists)
2233eed0 docs | no entry: docs (spec lines)
ecd9c07d test | no entry: internal fix (tests only)
df378d9e docs | no entry: docs (sources and write-back)
f934c691 test | no entry: internal fix (tests only)
d035a56b docs | no entry: docs (research note)
b3ebe65f docs | no entry: docs (Depends on lists)
fa2707e6 engine audit | no entry: internal fix (repeated-text finding advisory)
dfaa82f6 docs | no entry: docs (decision record)
f564dff3 engine audit | E0.3.0-14
6a239c4a engine loop | E0.3.0-14
c7fbbe01 engine audit | E0.3.0-14
cb4d0dad engine executor | E0.3.0-9
d2c3e089 test | no entry: internal fix (tests only)
325d815c docs | no entry: docs (research note)
daf38d45 run-step i170c | no entry: step doc
a9603fd9 run-code i170c | E0.3.0-14
fd4f18ee docs | no entry: docs (research note)
e5b47806 run-phase i170c | E0.3.0-14
a413c583 run-phase i170c | E0.3.0-14
ba478369 run-phase i170c | E0.3.0-14
1701dbff run-phase i170c | E0.3.0-14
1e98080e run-phase i170c | E0.3.0-14
a7232f89 run-phase i170c | E0.3.0-14
11ebeca7 run-step i170c | no entry: step doc
55ac283b run-step i170c | no entry: step doc
1194e47a run-step i170c | no entry: step doc
0b6e2397 run-code i203a | E0.3.0-14
66943976 run-step i170c | no entry: step doc
3273d9e9 run-code i170c | E0.3.0-14
9b6d0609 run-step i170c | no entry: step doc
5b4ca06c run-code i170c | E0.3.0-14
e085f576 run-code i170c | E0.3.0-14
47b03828 run-phase i170c | E0.3.0-14
6e0006da run-phase i170c | E0.3.0-14
f8437f2c run-phase i170c | E0.3.0-14
1f6f8d25 run-phase i170c | E0.3.0-14
01a0c014 run-phase i170c | E0.3.0-14
7538d5cd run-phase i170c | E0.3.0-14
6fdce166 run-phase i170c | E0.3.0-14
c1ec34ab run-phase i170c | E0.3.0-14
5b673bd3 run-step i170c | no entry: step doc
57bb89f2 run-step i170c | no entry: step doc
709b14fa temperspec package | no entry: run internal (temperspec package change)
8ed36392 run-step i170c | no entry: step doc
99a725c9 run-step i170c | no entry: step doc
a44c9fbd engine fix | E0.3.0-15
1ba3b951 run-phase i203a | E0.3.0-14
7a2279a1 run-phase i203a | E0.3.0-14
85aaafac run-phase i203a | E0.3.0-14
0803ad1d run-code i170b | E0.3.0-7
887fed27 run-step i203a | no entry: step doc
c7001ef0 run-step i203a | no entry: step doc
739ba0e2 cli fix | no entry: internal fix (run --check warning counts, wording only)
4c07b09f run-phase i170b | E0.3.0-7
6b9e954a run-step i203a | no entry: step doc
83b64b1c run-code i170b | E0.3.0-7
5f368483 run-code i170b | E0.3.0-7
df2c1b59 run-code i201 | E0.3.0-14
c1b0bc01 test | no entry: internal fix (suite fixtures)
5d58f9cb run-phase i170b | E0.3.0-7
cfde205b run-phase i170b | E0.3.0-7
39a1312e run-phase i170b | E0.3.0-7
576f6dcd run-phase i170b | E0.3.0-7
29c380b5 run-phase i170b | E0.3.0-7
1d8d8142 run-phase i170b | E0.3.0-7
0d4dff6c run-phase i170b | E0.3.0-7
e4f2beac run-phase i170b | E0.3.0-7
c6b9f077 run-step i170b | no entry: step doc
47a7cfc3 run-phase i201 | E0.3.0-14
876bd949 run-phase i201 | E0.3.0-14
d01f1d18 run-phase i201 | E0.3.0-14
6f1b92af run-phase i201 | E0.3.0-14
2aca01f4 run-phase i201 | E0.3.0-14
e9f04c70 run-phase i201 | E0.3.0-14
12fd990c run-step i205 | no entry: step doc
a8f4843a run-code i205 | E0.3.0-11
aa96178b run-code i171b | E0.3.0-14
9ad6e5d9 run-step i201 | no entry: step doc
410c1b52 run-step i201 | no entry: step doc
e5432b03 run-code i171b | E0.3.0-14
0679f7c3 run-code i205 | E0.3.0-11
683f44a8 run-phase i205 | E0.3.0-11
82185868 run-phase i205 | E0.3.0-11
a9702180 run-phase i205 | E0.3.0-11
6d8f9bd8 run-code i172 | E0.3.0-14
3d2bfcf9 run-phase i205 | E0.3.0-11
029f3473 run-phase i205 | E0.3.0-11
07e8bcf1 run-phase i205 | E0.3.0-11
4a5f9473 run-step i205 | no entry: step doc
e31d3147 run-step i205 | no entry: step doc
8df644aa run-step i205 | no entry: step doc
355bd7bb run-step i205 | no entry: step doc
f0a1551e run-step i205 | no entry: step doc
b8b7d11a run-step i205 | no entry: step doc
3fffadad run-step i205 | no entry: step doc
2f6bd9ac run-step i205 | no entry: step doc
3fb480ba run-step i205 | no entry: step doc
d7fee0d4 run-step i205 | no entry: step doc
3c4ac0e3 run-phase i171b | E0.3.0-14
bf768b86 run-phase i171b | E0.3.0-14
95ea43ea run-phase i171b | E0.3.0-14
ffb72e60 run-phase i171b | E0.3.0-14
f9f71a19 run-phase i171b | E0.3.0-14
498b4987 run-phase i171b | E0.3.0-14
b9ad44ea run-step i171b | no entry: step doc
e940ef61 run-step i171b | no entry: step doc
3aa8036b run-code i172 | E0.3.0-14
6d7f303d run-code i171b | E0.3.0-14
f360d4c6 run-phase i171b | E0.3.0-14
04677dd5 run-phase i171b | E0.3.0-14
bb58e3fc run-phase i171b | E0.3.0-14
dd670b18 run-phase i171b | E0.3.0-14
e19b891d run-phase i171b | E0.3.0-14
1804ae79 run-phase i171b | E0.3.0-14
12717782 run-phase i171b | E0.3.0-14
145221e0 run-phase i171b | E0.3.0-14
d1240a05 run-step i171b | no entry: step doc
6d93ebc2 run-step i171b | no entry: step doc
d6a2f0f8 run-step i171b | no entry: step doc
33871948 run-step i172 | no entry: step doc
ec64ff2d run-step i171b | no entry: step doc
99c463f9 run-step i172 | no entry: step doc
e4eed137 run-step i171b | no entry: step doc
1c54a6f9 run-step i171b | no entry: step doc
f15cfa1d test | no entry: internal fix (suite isolation)
b52b7fbc run-code i170 | E0.3.0-14
586a6b45 run-code i170 | E0.3.0-14
158898fc run-code i169 | no entry: run internal
861d225a run-step i169 | no entry: step doc
08ef32cf run-step i170 | no entry: step doc
885efead run-step i169 | no entry: step doc
c7968270 run-step i170 | no entry: step doc
bee3e8c2 run-step i170 | no entry: step doc
b6504903 run-phase i153 | E0.3.0-17
d97eab7e run-phase i153 | E0.3.0-17
e7b8b7f3 run-step i169 | no entry: step doc
c1016bd3 run-phase i153 | E0.3.0-17
5ca6f4be run-step i170 | no entry: step doc
dc1c3694 run-code i171 | E0.3.0-14
858a65aa run-step i171 | no entry: step doc
07e3b86a run-step i171 | no entry: step doc
2434556d run-phase i153 | E0.3.0-17
3726bc35 engine fix judge | E0.3.0-11
9ef438e9 run-phase i153 | E0.3.0-17
3de0bef3 run-phase i153 | E0.3.0-17
bba9b72d run-phase i153 | E0.3.0-17
780cebb5 run-step i171 | no entry: step doc
9b4d909c run-step i153 | no entry: step doc
5253e3d0 run-code i123b | E0.3.0-17
5b193f1f run-step i153 | no entry: step doc
0289dbcc run-code i123b | E0.3.0-17
9a9ac3de run-step i21b | no entry: step doc
6b4a7f24 run-step i21b | no entry: step doc
62077b71 run-step i21b | no entry: step doc
c498dc29 run-code i21b | E0.3.0-17
52176989 run-phase i123b | E0.3.0-17
bc1dcdbd run-phase i123b | E0.3.0-17
358dc994 run-phase i123b | E0.3.0-17
74c02892 run-phase i123b | E0.3.0-17
280b9f4f run-phase i123b | E0.3.0-17
402ecd1d run-phase i123b | E0.3.0-17
a7500bb3 run-phase i123b | E0.3.0-17
dd607bb8 run-phase i123b | E0.3.0-17
13612228 run-step i123b | no entry: step doc
2436217d run-step i123b | no entry: step doc
05ae4b2c run-step i123b | no entry: step doc
59cb12d6 run-code i21b | E0.3.0-17
074df10e run-step i123b | no entry: step doc
685fc407 test | no entry: internal fix (suite isolation)
5e67a592 run-step i123b | no entry: step doc
a880075b test | no entry: internal fix (suite isolation)
118c6b35 run-phase i21b | E0.3.0-17
d78cb8c9 run-phase i21b | E0.3.0-17
4051e85c run-phase i21b | E0.3.0-17
492d2e56 run-phase i21b | E0.3.0-17
42001842 run-phase i21b | E0.3.0-17
810728d1 run-phase i21b | E0.3.0-17
f4263a45 run-phase i21b | E0.3.0-17
307cce4f run-phase i21b | E0.3.0-17
f6e4df71 run-step i21b | no entry: step doc
e985a8a2 run-step i21b | no entry: step doc
de093599 run-step i21b | no entry: step doc
7de87318 run-code i123 | E0.3.0-17
09da6826 run-step i21b | no entry: step doc
cd938dc5 run-step i21b | no entry: step doc
3b337ea6 run-phase i123 | E0.3.0-17
4f85204f run-phase i123 | E0.3.0-17
e9d8146b run-phase i123 | E0.3.0-17
9f7f2c59 run-phase i123 | E0.3.0-17
01ac244f run-phase i123 | E0.3.0-17
18e1933b run-step i21b | no entry: step doc
24a9701b docs | no entry: docs (repository prepared for going public)
de5290b1 run-phase i148 | no entry: run internal (run facts)
96c4f980 run-step i123 | no entry: step doc
5872aa37 run-step i123 | no entry: step doc
8c93b14d run-code i144b | E0.3.0-17
daba6f59 run-code i123 | E0.3.0-17
9b3f3419 run-step i148 | no entry: step doc
9f0aeb0d run-code i123 | E0.3.0-17
65c1cbf4 run-code i144b | E0.3.0-17
6bbede7e run-step i144b | no entry: step doc
714f2314 run-phase i123 | E0.3.0-17
dd2d9b86 run-phase i123 | E0.3.0-17
a31f93ae run-phase i123 | E0.3.0-17
a43ca34e run-phase i123 | E0.3.0-17
0d7eb43e run-phase i123 | E0.3.0-17
100adf0e run-phase i123 | E0.3.0-17
6f25d3bc run-phase i123 | E0.3.0-17
527fcda8 run-step i123 | no entry: step doc
d276273c run-step i123 | no entry: step doc
555a74c6 run-step i123 | no entry: step doc
870983e0 run-phase i21 | E0.3.0-17
072cbc86 run-step i123 | no entry: step doc
3bbc6895 run-code i144 | E0.3.0-17
f708507b run-step i123 | no entry: step doc
4900fb61 run-code i144 | E0.3.0-17
e7563168 run-phase i21 | E0.3.0-17
a41cbb25 run-phase i21 | E0.3.0-17
f63b8078 run-phase i21 | E0.3.0-17
98810ad2 run-phase i21 | E0.3.0-17
a2fc4b4d run-phase i21 | E0.3.0-17
c37bfad9 run-step i21 | no entry: step doc
ef70b666 run-step i144 | no entry: step doc
7b59257e run-step i123 | no entry: step doc
5a6018a1 run-code i7 | E0.3.0-13
b53a0231 run-step i7 | no entry: step doc
19ac3d42 engine fix | no entry: internal fix (git 2.39, restores intended behaviour)
048aed50 docs | no entry: docs (documents named by slug)
97f9cff8 docs | no entry: docs (citations)
02a2a198 style | no entry: internal fix (tests only)
a2a9a238 docs | no entry: docs (documents named by slug)
02b768f8 engine loop | no entry: internal fix (proposer and reading-step text)
451be750 engine fix | E0.3.0-7
355a56ca engine loop | E0.3.0-7
fa823c73 docs | no entry: docs (spec text)
e96ea8e6 docs | no entry: docs (spec text)
723b3cbc engine | no entry: internal fix (type annotations)
2165d0ae docs | no entry: docs (research note)
42a9552d engine loop | no entry: internal fix (loop issue filing)
47636acf run-code i63-64 | no entry: run internal
4d0e40be test | no entry: internal fix (tests only)
3fc62010 run-code i65 | no entry: run internal
1f441149 run-code i9 | E0.3.0-13
bdb12060 run-step i9 | no entry: step doc
ec5876c0 run-code i9 | E0.3.0-13
3a342ff7 run-code i16 | E0.3.0-13
ab2528b0 run-step i9 | no entry: step doc
9e7f10a3 run-step i9 | no entry: step doc
d5677862 run-step i16 | no entry: step doc
ce8f60ef run-step i16 | no entry: step doc
57a46a15 run-step i16 | no entry: step doc
8079b6ab run-step i9 | no entry: step doc
34b4bc57 run-step i16 | no entry: step doc
a3c8ee8a run-step i16 | no entry: step doc
da56fbe6 run-step i16 | no entry: step doc
3d152cee run-step i16 | no entry: step doc
d4278513 run-step i9 | no entry: step doc
91413a02 run-step i9 | no entry: step doc
df444067 run-step i9 | no entry: step doc
0f9f8d72 run-code i58 | E0.3.0-13
0ec6e48e run-code i6-8 | E0.3.0-13
eb7908db run-step i16 | no entry: step doc
49eb87b3 run-step i16 | no entry: step doc
1cb3b7d8 run-step i6-8 | no entry: step doc
e399bcc5 run-code i17-18 | E0.3.0-13
60c0e1c7 run-code i6-8 | E0.3.0-13
cdf7fbad run-step i17-18 | no entry: step doc
264fcc71 run-step i17-18 | no entry: step doc
6a38f146 cli fix | no entry: internal fix (Python 3.11 parse, restores intended behaviour)
feb4593e run-code i17-18 | E0.3.0-13
351e0a6d run-step i58 | no entry: step doc
a879d530 run-step i6-8 | no entry: step doc
2ce07181 run-step i6-8 | no entry: step doc
058c0696 run-step i6-8 | no entry: step doc
20e67712 run-step i17-18 | no entry: step doc
582d880a run-step i17-18 | no entry: step doc
9b41e0da run-step i17-18 | no entry: step doc
ffdb6549 run-step i17-18 | no entry: step doc
6640bae5 run-step i6-8 | no entry: step doc
f6089317 run-step i6-8 | no entry: step doc
7c629fb8 run-step i17-18 | no entry: step doc
06a7dc1b run-step i6-8 | no entry: step doc
8d59a4d4 run-step i17-18 | no entry: step doc
a5432345 run-step i17-18 | no entry: step doc
7efd34cd run-step i6-8 | no entry: step doc
838fed9b docs | no entry: docs (issue references)
aede50ff docs | no entry: docs (design reasoning)
04d3bc4e docs | no entry: docs (spec split)
0a25c393 docs | no entry: docs (spec ids)
7bc586aa test | no entry: internal fix (tests only)
9ab25bdc run-code t-30e1f2509b | no entry: run internal
118fac09 run-code t-30e1f2509b | no entry: run internal
321162da run-code t-30e1f2509b | no entry: run internal
e263c6e0 run-code t-30e1f2509b | no entry: run internal
60255834 run-code i132 | no entry: run internal
107829ea run-code i132 | no entry: run internal
1b15585d run-step i132 | no entry: step doc
851be750 docs | no entry: docs (spec ids)
e8aaa766 run-code i129 | no entry: run internal
7b3e402d run-code i124 | no entry: run internal
a7b43012 run-step i129 | no entry: step doc
8a82af7c run-step i124 | no entry: step doc
c8521f32 run-code i58 | E0.3.0-13
e36195af docs | no entry: docs (plan table)
09db6699 run-step i58 | no entry: step doc
0c079e02 run-step i58 | no entry: step doc
88cabd07 run-step i58 | no entry: step doc
92cf40e5 run-code i58 | E0.3.0-13
93ff059c run-step i58 | no entry: step doc
947067a1 run-step i58 | no entry: step doc
a129baf1 run-step i58 | no entry: step doc
16782c70 run-step i58 | no entry: step doc
33b7eeb4 run-code i61 | E0.3.0-13
da0ebe67 run-step i61 | no entry: step doc
d891a87c run-step i61 | no entry: step doc
5ac8ab44 run-code i61 | E0.3.0-13
ab8e2f78 run-step i61 | no entry: step doc
6934f51c run-step i61 | no entry: step doc
af473ae3 docs | no entry: docs (renamed ids)
198694f1 run-step i61 | no entry: step doc
73e745a7 run-step i61 | no entry: step doc
1703d769 docs | no entry: docs (task notes moved)
32d11271 run-code i126 | no entry: run internal
77379974 run-step i61 | no entry: step doc
6408e10a run-code i59 | E0.3.0-13
34b24241 run-code i59 | E0.3.0-13
bab277ca run-step i126 | no entry: step doc
d624e3eb run-step i61 | no entry: step doc
46a85251 run-code i59 | E0.3.0-13
aacde4ad run-code i111b | no entry: run internal
b3aed39e run-step i111b | no entry: step doc
c4759eba run-step i59 | no entry: step doc
dc1a6505 run-step i111b | no entry: step doc
ac5dd3ef run-step i111b | no entry: step doc
ad0e1085 run-step t-30e1f2509b | no entry: step doc
059a6819 run-step i111b | no entry: step doc
f827cd0e docs | no entry: docs (citations)
4ee2aa9b docs | no entry: docs (backlog removed)
b5788f34 engine executor | E0.3.0-9, E0.3.0-16
fa8b869a docs | no entry: docs (assessment note)
1ff53e04 run-code r3-t4-1b | E0.3.0-2
0b30b356 run-code r3-t4-1b | E0.3.0-2
df514895 run-step r3-t4-1b | no entry: step doc
13888e29 run-step r3-t4-1b | no entry: step doc
454ff62d run-step r3-t4-1b | no entry: step doc
a0757243 run-step r3-t4-1b | no entry: step doc
9128fd9d run-step r3-t4-1b | no entry: step doc
917af2b0 run-code r3-t4-1b | E0.3.0-2
93de2663 run-step r3-t4-1b | no entry: step doc
dbe68646 run-code r3-t4-1b | E0.3.0-2
b3761b25 run-code r3-t4-1b | E0.3.0-2
e0885192 run-code r3-t4-2 | E0.3.0-2
c77783a8 run-step r3-t4-1b | no entry: step doc
f80832d0 run-step r3-t4-1b | no entry: step doc
a59035fd run-step r3-t4-1b | no entry: step doc
92e674b1 run-step r3-t4-1b | no entry: step doc
93c36256 run-step r3-t4-2 | no entry: step doc
28eec034 run-step r3-t4-2 | no entry: step doc
6b01e21d run-step r3-t4-2 | no entry: step doc
83bcef36 run-step r3-t4-1b | no entry: step doc
c7249e54 run-step r3-t4-2 | no entry: step doc
f24b0c7a run-step r3-t4-1b | no entry: step doc
235994e3 test live L-39 | E0.3.0-4
33473041 run-code r3-t3-2 | E0.3.0-1
518bc0c4 run-step r3-t3-2 | no entry: step doc
b1315a47 run-step r3-t3-2 | no entry: step doc
f6ed5a39 run-code r3-t3-2 | E0.3.0-1
eef0c810 run-step r3-t3-2 | no entry: step doc
a8fde5ae run-step r3-t3-2 | no entry: step doc
a25b6f79 run-step r3-t3-2 | no entry: step doc
9e8ccd36 run-step r3-t3-2 | no entry: step doc
df97b134 run-step r3-t3-2 | no entry: step doc
b926d672 engine fix | no entry: internal fix (fire key check, a rule the specs already stated)
edea60e8 docs | no entry: docs (code report)
a0e2a43d run-code r3-t3-1 | E0.3.0-1
d16be02a run-code r3-t3-1 | E0.3.0-1
6c3feb0c run-step r3-t3-1 | no entry: step doc
378e9c3b run-step r3-t3-1 | no entry: step doc
07a171f0 run-code r3-t3-1 | E0.3.0-1
2a9c6b2d run-step r3-t3-1 | no entry: step doc
0729dbbe run-step r3-t3-1 | no entry: step doc
e4f1b48a run-code r3-t3-1 | E0.3.0-1
51f8b69f run-step r3-t3-1 | no entry: step doc
1800abbf run-step r3-t3-1 | no entry: step doc
a51c56f8 run-step r3-t3-1 | no entry: step doc
aca39d9d run-step r3-t3-1 | no entry: step doc
09cf6092 run-step r3-t3-1 | no entry: step doc
db677b82 engine fix | no entry: internal fix (upgrade --check lists not_touched, behaviour WUP-B1 already stated)
c3e0b9cd cli schedule | E0.3.0-12
46bee480 run-code r3-t5-2 | E0.3.0-6
e6745de9 run-code r3-t2-3 | E0.3.0-3
af6953dd run-code r3-t5-2 | E0.3.0-6
efde3d11 run-step r3-t2-3 | no entry: step doc
2f5c3f83 run-step r3-t2-3 | no entry: step doc
7db5f6f3 run-step r3-t2-3 | no entry: step doc
ee0988ff run-code r3-t2-3 | E0.3.0-3
93fe85e0 run-step r3-t2-3 | no entry: step doc
ff5aa01e run-step r3-t2-3 | no entry: step doc
f7b64125 run-step r3-t2-3 | no entry: step doc
92cd55b5 run-step r3-t2-3 | no entry: step doc
b3d52ba1 run-step r3-t5-2 | no entry: step doc
c1708b27 run-step r3-t5-2 | no entry: step doc
1baa64ac run-step r3-t5-2 | no entry: step doc
b6514b9e run-step r3-t5-2 | no entry: step doc
1733a27b docs | no entry: docs (task notes moved)
c0eec684 run-step r3-t2-3 | no entry: step doc
3c702656 run-step r3-t2-3 | no entry: step doc
e0558138 run-step r3-t2-3 | no entry: step doc
d246cdb8 test live L-32 | E0.3.0-3
e6372d76 docs | no entry: docs (spec split)
b80c335b docs live-check | E0.3.0-18
f9904c81 run-code r3-t5-1 | E0.3.0-6
4c0be374 run-code r3-t2-2 | E0.3.0-3
545a36e7 engine fix | E0.3.0-3, E0.3.0-18
ab88a800 run-code r3-t2-2 | E0.3.0-3
ba9f9a15 run-code r3-t8-1 | E0.3.0-4
a6da7154 docs | no entry: docs (plan restored)
d646c6cb run-step r3-t8-2 | no entry: step doc
934104cb run-code r3-t8-1 | E0.3.0-4
2f303823 run-code r3-t8-2 | E0.3.0-4
32779ae6 run-step r3-t2-2 | no entry: step doc
9e1df37d run-step r3-t2-2 | no entry: step doc
556f31d9 run-step r3-t2-2 | no entry: step doc
eb2ed082 run-step r3-t2-2 | no entry: step doc
83af8646 docs | no entry: docs (code report)
97abaeee docs | no entry: docs (plan restored)
11dfc3ea docs | no entry: docs (plan restored)
66086463 test | no entry: internal fix (tests only)
20e55713 run-code r3-t8-3 | E0.3.0-4
28eb01ae run-code r3-t2-1a | E0.3.0-3
b2c03867 run-code r3-t2-1a | E0.3.0-3
2fdc82b5 run-code r3-t8-4 | E0.3.0-4
6139e039 run-step r3-t5-1 | no entry: step doc
a0be7d83 run-step r3-t8-1 | no entry: step doc
ff150f91 run-step r3-t8-1 | no entry: step doc
7b9d85cb run-step r3-t8-1 | no entry: step doc
2397a901 run-step r3-t8-1 | no entry: step doc
7df1ce35 run-step r3-t8-4 | no entry: step doc
0af69f60 run-step r3-t5-1 | no entry: step doc
359c8edd run-step r3-t8-4 | no entry: step doc
700fc836 run-step r3-t8-2 | no entry: step doc
b01fe6df run-step r3-t2-1a | no entry: step doc
6e584f89 run-step r3-t8-2 | no entry: step doc
0dffbed9 run-step r3-t2-1a | no entry: step doc
22490c3c run-step r3-t8-4 | no entry: step doc
73e92c13 run-step r3-t8-2 | no entry: step doc
7d5c9bcf run-step r3-t2-1a | no entry: step doc
633496d8 run-step r3-t8-4 | no entry: step doc
ea46b1d7 run-step r3-t8-2 | no entry: step doc
c75401b4 run-step r3-t2-1a | no entry: step doc
ec2f31fd temperspec package | no entry: run internal (temperspec package change)
72c4e3ba docs | no entry: docs (plan row)
2ba3ee19 run-step r3-t8-3 | no entry: step doc
d00453a4 run-step r3-t8-3 | no entry: step doc
5b140338 run-step r3-t8-3 | no entry: step doc
5041d8b7 run-step r3-t8-3 | no entry: step doc
47a6264e run-step r3-t8-3 | no entry: step doc
81eae35e run-step r3-t8-4 | no entry: step doc
843c8d0b run-step r3-t8-1 | no entry: step doc
06879311 run-step r3-t8-2 | no entry: step doc
1af6ed63 run-step r3-t8-3 | no entry: step doc
1a07c7b6 run-step r3-t2-1a | no entry: step doc
e77aab7d docs live-probe | E0.3.0-18
f64b509c engine fix | E0.3.0-10
44a39357 run-code r3-t1-2 | E0.3.0-5
1553f993 run-code r3-t1-2 | E0.3.0-5
d62f84e4 run-step r3-t1-2 | no entry: step doc
9b572c95 run-step r3-t1-2 | no entry: step doc
25aebe8b run-step r3-t1-2 | no entry: step doc
9b027775 run-step r3-t1-2 | no entry: step doc
887b6391 docs | no entry: docs (finished run record)
47869c0d docs | no entry: docs (plan listing)
a3b3e7eb docs | no entry: docs (backlog record)
be4dccb5 run-code speedup-runs | no entry: run internal (run speed inside the engine)
bebfebd8 run-code loop-fixes | E0.3.0-8
8eed3bb8 run-step speedup-runs | no entry: step doc
e670d520 run-step loop-fixes | no entry: step doc
d5ea4007 run-step loop-fixes | no entry: step doc
b43dd241 run-step loop-fixes | no entry: step doc
05e15b23 run-step loop-fixes | no entry: step doc
06e8260b run-step loop-fixes | no entry: step doc
f322143b docs | no entry: docs (release 3 record)
7f16dda1 engine loop | no entry: internal fix (loop thinks at max effort)
e69c34f4 run-code r3-t1-1b | E0.3.0-5
faf4f5c8 run-code r3-t1-1b | E0.3.0-5
d49c0033 docs | no entry: docs (section references)
8e254d4f run-code r3-t1-1b | E0.3.0-5
e16fb098 run-code r3-t1-1b | E0.3.0-5
ee4fcc25 run-step r3-t1-1b | no entry: step doc
ff736297 run-step r3-t1-1b | no entry: step doc
a75505a8 run-step r3-t1-1b | no entry: step doc
e8c1df3c run-step r3-t1-1b | no entry: step doc
f824385b specs migration | no entry: docs
5cde5d3a specs migration | no entry: docs
6844ec74 specs migration | no entry: docs
6cdcb75e specs migration | no entry: docs
4c68a1d6 specs migration | no entry: docs
0cab67e4 specs migration | no entry: docs
a108a5c0 specs migration | no entry: docs
5220a1be specs migration | no entry: docs
b056bc2d specs migration | no entry: docs
991eba67 specs migration | no entry: docs
ab74cbde specs migration | no entry: docs
ee29f3ec specs migration | no entry: docs
9f5dca0d specs migration | no entry: docs
08cb2955 specs migration | no entry: docs
717abc01 specs migration | no entry: docs
77665f4e specs migration | no entry: docs
db2e4834 specs migration | no entry: docs
773d4f09 specs migration | no entry: docs
de071e31 specs migration | no entry: docs
65cce8c5 specs migration | no entry: docs
01f3da14 specs migration | no entry: docs
fd99e898 specs migration | no entry: docs
18ee9503 specs migration | no entry: docs
add52a7f specs migration | no entry: docs
d855811d specs migration | no entry: docs
802d7273 specs migration | no entry: docs
60cbbc89 specs migration | no entry: docs
11c8f188 specs migration | no entry: docs
9c7cca13 specs migration | no entry: docs
8a0c9ced specs migration | no entry: docs
f8aab075 specs migration | no entry: docs
bf5a9b8e specs migration | no entry: docs
3880a06a specs migration | no entry: docs
17c8b730 specs migration | no entry: docs
2df35728 specs migration | no entry: docs
4a8085de specs migration | no entry: docs
4840a9b0 specs migration | no entry: docs
e91320d8 specs migration | no entry: docs
47ac6e61 specs migration | no entry: docs
dd3d959c docs | no entry: docs (decision records accepted)
df47e073 specs migration | no entry: docs
61fe7494 specs migration | no entry: docs
bb14ab1c specs migration | no entry: docs
c7843b1f specs migration | no entry: docs
97480610 specs migration | no entry: docs
c763429b specs migration | no entry: docs
c6557f44 specs migration | no entry: docs
c2c80881 docs | no entry: docs (release 3 scope)
23cde6d6 docs | no entry: docs (release 3 plan)
15cc6efe docs | no entry: docs (release 3 preparation)
5d86a3a6 engine fix | no entry: internal fix (authoring takes units release 2 already had)
d8c2bfae docs | no entry: docs (live-check records)
c771fd5e engine fix | no entry: internal fix (resume of a thread from before the engine record, restores intended behaviour)
d0fb075d docs | no entry: docs (CHK exception)
8a6315a3 engine fix judge | E0.3.0-11
72dc9e1f test | E0.3.0-18
d1c71711 engine fix judge | E0.3.0-11
fc4223c5 docs | no entry: docs (release status)
66268317 engine feat | no entry: internal fix (a step route's record holds values it read; no documented surface changed)
053c9ac5 engine fix judge | E0.3.0-11
5949e876 engine feat | no entry: internal fix (rung 8 keeps a pass; behaviour the specs already stated)
19f9cff5 engine fix | no entry: internal fix (restamp keeps entries, behaviour already stated)
b4f2cc76 temperspec fix | no entry: run internal (judge seeds and briefs)
dacf4f3f docs | no entry: docs (research note)
51afafd6 docs | no entry: docs (live-check records)
9af137be engine fix | no entry: internal fix (rung 8 expectation, isolation probe)
d018eb57 temperspec package | no entry: run internal (temperspec package change)
d2df782c docs | no entry: docs (live-check records)
e8971e7e docs | no entry: docs (release 2 plan marked)
bebec64e engine | no entry: internal fix (type checker findings)
```
