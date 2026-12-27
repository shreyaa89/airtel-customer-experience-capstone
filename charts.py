import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

def chart_city_bar(tickets):
 d=tickets[tickets.resolution_hours.notna() & tickets.city.isin(['Bengaluru','Delhi','Hyderabad','Mumbai'])];s=d.groupby('city').resolution_hours.mean();fig,ax=plt.subplots();s.plot(kind='bar',ax=ax);ax.set_ylim(bottom=0);ax.set_title(f'Mean resolution time: {s.mean():.1f} hours');return fig
def chart_resolution_hist(tickets):
 fig,ax=plt.subplots();tickets.resolution_hours.dropna().hist(bins=20,ax=ax);ax.set_title(f'Resolution time distribution: {tickets.resolution_hours.mean():.1f}h mean');return fig
def chart_corr_heatmap(features):
 fig,ax=plt.subplots();ax.imshow(features.select_dtypes('number').corr().fillna(0).to_numpy(),aspect='auto');ax.set_title(f'Feature correlations: {len(features)} subscribers');return fig
