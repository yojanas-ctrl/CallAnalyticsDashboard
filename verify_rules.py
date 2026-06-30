import pandas as pd
import app_main

df = pd.read_csv('data/cdr_report_2026-06-25.csv')
success_mask = app_main.get_success_mask(df)
incoming_mask = app_main.get_incoming_call_mask(df)
print('success_calls', int(success_mask.sum()))
print('failed_calls', int((~success_mask).sum()))
print('incoming_calls', int(incoming_mask.sum()))
