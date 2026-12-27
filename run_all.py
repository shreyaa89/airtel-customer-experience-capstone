import subprocess,sys
cmds=['python generate_data.py','python part_a_ingest.py','python part_a_clean.py','python part_a_impute_experiment.py','python build_db.py','python run_queries.py','python part_b_features.py','python part_b_reconcile.py','python part_c_stats.py','pytest -q tests/test_charts.py > outputs/pytest_charts.txt','python part_d_model.py','python part_e_extract.py','python rag.py','python part_e_guard_tests.py','python part_e_queue.py','pytest -q tests/test_app.py > outputs/pytest_app.txt']
for c in cmds:
 print('>>>',c,flush=True);r=subprocess.run(c,shell=True)
 if r.returncode:sys.exit(r.returncode)
