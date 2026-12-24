# Zippto Night Owl

Should a 10-minute grocery app keep delivering from midnight to 4 AM? This project cleans about 340,000 raw order rows, works out the margin on night orders and reads the free-delivery experiment.

**Decision:** end free night delivery, keep nights in Bengaluru, run a final 8-week trial in Mumbai, and stop nights in Gurugram and Hyderabad. The reasons and risks are on page 1 of the report.

| What | Where |
|---|---|
| Report and CFO memo | `report/Zippto_Night_Owl_Report.pdf` |
| 12 answers with their queries | `report/answers.md`, `sql/12_questions.sql` |
| Cleaning rules | `notebooks/02_clean.py` |
| Experiment readout | `report/experiment.md` |
| Unit economics | `report/unit_economics.md` |
| Bonus: day orders, forecast | `report/bonus.md` |
| How AI was used | `report/ai_note.md`, `report/ai_log.md` |
| Dashboard | `dashboard/app.py` |

## Run it
Put the contest files in `data/`, then:

```
bash run_all.sh
streamlit run dashboard/app.py
```

The raw data is not stored in this repo.
