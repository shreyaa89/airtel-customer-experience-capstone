import sqlite3,pandas as pd
from pathlib import Path
Path('data').mkdir(exist_ok=True)
def main():
 c=sqlite3.connect('data/care.db');c.execute('PRAGMA foreign_keys=ON')
 c.executescript("""
 DROP TABLE IF EXISTS monthly_usage;DROP TABLE IF EXISTS tickets;DROP TABLE IF EXISTS subscribers;DROP TABLE IF EXISTS agents;DROP TABLE IF EXISTS plans;
 CREATE TABLE plans(plan_id TEXT PRIMARY KEY,plan_name TEXT UNIQUE NOT NULL,line TEXT NOT NULL,monthly_price_inr REAL NOT NULL,data_cap_gb REAL NOT NULL);
 CREATE TABLE agents(agent_id TEXT PRIMARY KEY,agent_name TEXT NOT NULL,city TEXT NOT NULL,hours_before REAL NOT NULL,hours_after REAL NOT NULL);
 CREATE TABLE subscribers(subscriber_id TEXT PRIMARY KEY,name TEXT NOT NULL,phone TEXT UNIQUE NOT NULL,city TEXT NOT NULL,plan_id TEXT NOT NULL REFERENCES plans(plan_id),contract TEXT NOT NULL,tenure_months INTEGER NOT NULL,monthly_charges_inr REAL NOT NULL,support_calls_30d INTEGER NOT NULL DEFAULT 0,autopay INTEGER NOT NULL,signup_date TEXT,cancellation_reason TEXT,retention_offer_declined INTEGER NOT NULL,churned INTEGER NOT NULL,country TEXT NOT NULL DEFAULT 'India');
 CREATE TABLE tickets(ticket_id TEXT PRIMARY KEY,subscriber_id TEXT NOT NULL REFERENCES subscribers(subscriber_id),created_at TEXT NOT NULL,category TEXT NOT NULL,channel TEXT NOT NULL,priority TEXT NOT NULL,city TEXT NOT NULL,agent_id TEXT NOT NULL REFERENCES agents(agent_id),resolution_hours REAL,text TEXT NOT NULL);
 CREATE TABLE monthly_usage(subscriber_id TEXT NOT NULL REFERENCES subscribers(subscriber_id),month TEXT NOT NULL,data_gb REAL NOT NULL,PRIMARY KEY(subscriber_id,month));""")
 for f in ['plans','agents']:
  pd.read_csv(f'data/{f}.csv').to_sql(f,c,if_exists='append',index=False)
 s=pd.read_csv('data/clean/subscribers.csv');s=s[['subscriber_id','name','phone','city','plan_id','contract','tenure_months','monthly_charges_inr','support_calls_30d','autopay','signup_date','cancellation_reason','retention_offer_declined','churned']].copy();s['autopay']=(s.autopay=='Yes').astype(int);s.to_sql('subscribers',c,if_exists='append',index=False)
 t=pd.read_csv('data/clean/tickets.csv');t.to_sql('tickets',c,if_exists='append',index=False)
 pd.read_csv('data/clean/monthly_usage.csv').to_sql('monthly_usage',c,if_exists='append',index=False)
 pd.DataFrame([(x,c.execute(f'SELECT COUNT(*) FROM {x}').fetchone()[0]) for x in ['plans','subscribers','agents','tickets','monthly_usage']],columns=['table','rows']).to_csv('outputs/db_counts.csv',index=False)
 # constraint checks
 checks=[]
 for name,sql in [('fk_unknown_plan',"INSERT INTO subscribers VALUES('SX','N','9000000000','Delhi','P99','one-year',1,100,0,0,NULL,NULL,0,0,'India')"),('pk_duplicate',"INSERT INTO subscribers(subscriber_id,name,phone,city,plan_id,contract,tenure_months,monthly_charges_inr,support_calls_30d,autopay,retention_offer_declined,churned) SELECT subscriber_id,name,'9888888888',city,plan_id,contract,tenure_months,monthly_charges_inr,0,0,0,0 FROM subscribers LIMIT 1"),('unique_phone',"INSERT INTO subscribers(subscriber_id,name,phone,city,plan_id,contract,tenure_months,monthly_charges_inr,support_calls_30d,autopay,retention_offer_declined,churned) SELECT 'SY',name,phone,city,plan_id,contract,tenure_months,monthly_charges_inr,0,0,0,0 FROM subscribers LIMIT 1"),('not_null_name',"INSERT INTO subscribers(subscriber_id,name,phone,city,plan_id,contract,tenure_months,monthly_charges_inr,support_calls_30d,autopay,retention_offer_declined,churned) VALUES('SZ',NULL,'9777777777','Delhi','P01','one-year',1,100,0,0,0,0)"),('fk_unknown_subscriber',"INSERT INTO tickets VALUES('TX','S9999','2026-10-01','billing','app','Low','Delhi','A01',2,'x')")]:
  try:c.execute(sql);checks.append((name,False,''))
  except sqlite3.IntegrityError as e:checks.append((name,True,str(e)))
  c.rollback();c.execute('PRAGMA foreign_keys=ON')
 try:
  c.execute("INSERT INTO subscribers(subscriber_id,name,phone,city,plan_id,contract,tenure_months,monthly_charges_inr,autopay,retention_offer_declined,churned) VALUES('SD','Default Test','9666666666','Delhi','P01','one-year',1,100,0,0,0)")
  got=c.execute("SELECT country,support_calls_30d FROM subscribers WHERE subscriber_id='SD'").fetchone()
  checks.append(('defaults',False,f'country={got[0]};support_calls_30d={got[1]}'))
 except sqlite3.IntegrityError as e: checks.append(('defaults',True,str(e)))
 c.rollback()
 pd.DataFrame(checks,columns=['test','raised','message']).to_csv('outputs/constraint_tests.csv',index=False);c.close()
if __name__=='__main__':main()
