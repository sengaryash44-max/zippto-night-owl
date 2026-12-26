# Zippto Night Owl analysis

- `report.pdf`: CFO memo (page 1), data quality, 12 answers with queries, unit economics, experiment, AI judgment
- `sql/`: cleaning and the 12 questions (SQLite)
- `run.py` rebuilds the data and `answers.md`; `analysis.py` does economics, experiment and forecast
- `app.py`: Streamlit dashboard

```
pip install -r requirements.txt
python run.py path/to/unzipped_dataset
python analysis.py path/to/unzipped_dataset
streamlit run app.py
```
Live dashboard:(https://zippto-night-owl-yash.streamlit.app/)
