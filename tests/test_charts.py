import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt,pandas as pd
from charts import chart_city_bar,chart_resolution_hist,chart_corr_heatmap

def test_city():
 f=chart_city_bar(pd.read_csv('data/clean/tickets.csv'));a=f.axes[0];assert any(x.isdigit() for x in a.get_title());assert a.get_ylim()[0]==0;assert a.get_legend() is None;plt.close(f)
def test_hist():
 f=chart_resolution_hist(pd.read_csv('data/clean/tickets.csv'));a=f.axes[0];assert any(x.isdigit() for x in a.get_title());assert len(a.patches)>5;plt.close(f)
def test_corr():
 f=chart_corr_heatmap(pd.read_csv('outputs/subscriber_features.csv'));assert any(x.isdigit() for x in f.axes[0].get_title());plt.close(f)
