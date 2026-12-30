# B27 · Does a change of scale change the suggested aggregation?

Run `python3 replay.py | diff -u results.csv -` here. This isolates the summarize component with role fixed to measure. The learned arm scores the shipped weight rows with Python floats. The rule arm calls rules.propose. The masked control removes lexical evidence from the learned scores. All arms have zero human review time. Only the scorer sees the expected aggregation. The meanings describe the intended reporting task.

Twelve synthetic names have prefixes absent from words.csv. Cases were written before scoring (SHA256 4199339f52a50b1091329c7b05f54a8d3f31cc715c61709a664e8ab0cafba5ee). Familiar suffixes are intentional. Each column gets the same six decimal values in its own one-column table. The exploratory second pass multiplies all values by ten, preserving the aggregation target. Count each pass separately.

|Scale|Learned|Rule|Masked|
|---|---|---|---|
|1|7/12|10/12|7/12|
|10|9/12|10/12|7/12|

For zephyr_kwh, the six interval readings total 2.04. Averaging gives 0.34. The learned average wins by 0.9176 logit units because the unit-range feature adds 2.2248. Rescaling removes that feature and sum wins by 1.3072. Only jasper_receipts also flips. The rule misses both temperature and frequency because neither name contains an averaging token. This small constructed stress test supports flagging scale-sensitive proposals for review. It does not establish a general winner or measure human review speed.
