# estl/: global audit of the averaging interval of PM records in the OpenAQ archive

Code and derived results for the Letter "Hourly particulate matter records in a global open
air-quality archive are often 24-hour running means" (Yoo, Kim, Lee, Kang; submitted to
Environmental Science & Technology Letters).

All inputs are public and fetched by the scripts (no API key): the OpenAQ archive
(s3 bucket openaq-data-archive), the ACT Government air-quality open data (Socrata 94a5-zqnn) and
the CAMS global forecast through the Open-Meteo air-quality API. Raw downloads are not redistributed.

| step | script | output (results/) |
|---|---|---|
| samples | code/a1_sample_fetch.py, code/a1b_assemble.py | (data/, not included) |
| detector, prevalence | code/a2_detect.py | a2_pilot_3000*, a2_main_15000* |
| calibration, validation | code/a2b_calib.py, code/a3_validate.py | a2b_ref_features.csv, a3_validation.json |
| sanity checks | code/a4_sanity.py | a4_sanity.json |
| model comparison | code/a5_impact.py, code/a12_within_country.py | a5_*, a12_* |
| coordinates of all locations | code/a6_geo_index.py | geo_index_cc.csv |
| ground truth (ACT) | code/a7_groundtruth_act.py | a7_groundtruth_act.json |
| census | code/a8_census.py, code/a9_cluster_ci.py | a8_census_*, a9_cluster_ci.json |
| figures, SI tables | code/a10_figures.py, code/a13_si_tables.py | figures/, manuscript/si_*.tex |
| validation by rule, corrected prevalence | code/a17_validation_by_rule.py, code/a18_corrected_prevalence.py | a17_*, a18_* |
| peaks and timing | code/a19_exposure_relevance.py | a19_* |
| window-length scan, Australia by jurisdiction | code/a21_window_scan.py, code/a23_window_summary.py, code/a22_au_states.py | a21_*, a22_*, a23_* |
| census by station type | code/a26_station_type.py | a26_station_type.json |
| completion reports (Korean; not part of the analysis) | code/a15_reports.py, code/a16_step8.py | — |
| number check | code/a11_verify_letter.py | (prints 53 phrases, 0 missing) |

Detector: r24_inc = corr(dx_t, dx_{t-24}) of hourly increments, acf1 = lag-1 autocorrelation;
strict rule r24_inc <= -0.04 and acf1 >= 0.99; lenient rule <= 0.00 and >= 0.96.
Requirements: numpy, pandas, scipy, reverse_geocoder, matplotlib.
