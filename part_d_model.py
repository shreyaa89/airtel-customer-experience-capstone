import pandas as pd,numpy as np,json,time
from sklearn.model_selection import train_test_split,StratifiedKFold,cross_validate,cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import *
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier,GradientBoostingClassifier
from imblearn.over_sampling import SMOTE
from sklearn.base import clone
D=pd.read_csv('outputs/subscriber_features.csv'); y=D.churned; nums=['tenure_months','monthly_charges_inr','support_calls_30d','autopay','tickets_90d','avg_resolution_hours','high_priority_tickets','usage_change_pct','usage_3m_avg_gb'];cats=['line','contract']; candidates=nums+cats
D[['tickets_90d','high_priority_tickets']]=D[['tickets_90d','high_priority_tickets']].fillna(0)
X=pd.get_dummies(D[candidates],columns=cats,drop_first=True).astype(float)
Xtr,Xte,ytr,yte,itr,ite=train_test_split(X,y,D.index,test_size=.2,random_state=42,stratify=y)
pipe=lambda model:make_pipeline(SimpleImputer(strategy='median'),StandardScaler(),model)
lr=pipe(LogisticRegression(max_iter=1000,random_state=42));lr.fit(Xtr,ytr);p=lr.predict_proba(Xte)[:,1];
base={'train_rows':len(Xtr),'test_rows':len(Xte),'train_churners':int(ytr.sum()),'test_churners':int(yte.sum()),'lazy_accuracy':float(accuracy_score(yte,np.zeros(len(yte)))),'lazy_recall':0.0}
# leakage
leaks=pd.DataFrame({'retention_offer_declined':D.retention_offer_declined,'cancellation_reason':D.cancellation_reason.notna().astype(int)})
scan=[]
for f in nums+['retention_offer_declined','cancellation_reason']:
 z=leaks[f] if f in leaks else D[f]; z=pd.to_numeric(z,errors='coerce'); z=z.fillna(z.median() if z.notna().any() else 0);a=roc_auc_score(y,z);a=max(a,1-a);scan.append((f,a,a>=.9))
pd.DataFrame(scan,columns=['feature','single_feature_auc','flagged']).to_csv('outputs/leakage_scan.csv',index=False)
# comparison models
models={'lr':LogisticRegression(max_iter=1000,random_state=42),**{f'knn_k{k}':KNeighborsClassifier(n_neighbors=k) for k in [3,5,7,9,11]},'knn_k7_manhattan':KNeighborsClassifier(n_neighbors=7,p=1),'dt_entropy':DecisionTreeClassifier(criterion='entropy',random_state=42),'dt_gini':DecisionTreeClassifier(criterion='gini',random_state=42),'dt_entropy_d4':DecisionTreeClassifier(criterion='entropy',max_depth=4,random_state=42),**{f'rf_{n}':RandomForestClassifier(n_estimators=n,random_state=42) for n in [10,20,50,100]},'gb_lr0.1':GradientBoostingClassifier(learning_rate=.1,max_depth=3,n_estimators=100,random_state=42),'gb_lr0.5':GradientBoostingClassifier(learning_rate=.5,max_depth=3,n_estimators=100,random_state=42)}
cv=StratifiedKFold(5,shuffle=True,random_state=42); comp=[]
for name,m in models.items():
 t=time.time();z=cross_validate(pipe(m),Xtr,ytr,cv=cv,scoring={'f1':'f1','auc':'roc_auc','acc':'accuracy'},return_train_score=True,n_jobs=1);f=z['test_f1'];a=z['test_auc'];acc=z['test_acc'];tr=z['train_acc'];comp.append((name,f.mean(),f.std(ddof=1),a.mean(),a.std(ddof=1),a.mean()-2*a.std(ddof=1),a.mean()+2*a.std(ddof=1),acc.mean(),tr.mean(),(time.time()-t)/5))
pd.DataFrame(comp,columns=['model','cv_f1_mean','cv_f1_std','cv_auc_mean','cv_auc_std','cv_auc_low','cv_auc_high','cv_accuracy_mean','train_accuracy_mean','fit_seconds_mean']).to_csv('outputs/model_comparison.csv',index=False)
# imbalance
im=[]
for name,model in [('none',LogisticRegression(max_iter=1000,random_state=42)),('class_weight_balanced',LogisticRegression(max_iter=1000,random_state=42,class_weight='balanced'))]:
 z=pipe(model);z.fit(Xtr,ytr);pr=z.predict(Xte);pp=z.predict_proba(Xte)[:,1];im.append((name,accuracy_score(yte,pr),precision_score(yte,pr,zero_division=0),recall_score(yte,pr),f1_score(yte,pr),roc_auc_score(yte,pp)))
prep=pipe(LogisticRegression(max_iter=1000,random_state=42));prep.fit(Xtr,ytr);Xi=prep[:-1].transform(Xtr);Xt=prep[:-1].transform(Xte);xr,yr=SMOTE(random_state=42).fit_resample(Xi,ytr);sm=LogisticRegression(max_iter=1000,random_state=42).fit(xr,yr);pr=sm.predict(Xt);pp=sm.predict_proba(Xt)[:,1];im.append(('smote',accuracy_score(yte,pr),precision_score(yte,pr),recall_score(yte,pr),f1_score(yte,pr),roc_auc_score(yte,pp)))
pd.DataFrame(im,columns=['strategy','accuracy','precision','recall','f1','roc_auc']).to_csv('outputs/imbalance_comparison.csv',index=False)
# threshold grid
rows=[]
for th in np.arange(.1,.701,.05):
 pred=p>=th;tp=int(((pred)&(yte==1)).sum());fp=int(((pred)&(yte==0)).sum());fn=int(((~pred)&(yte==1)).sum());prec=precision_score(yte,pred,zero_division=0);rec=recall_score(yte,pred);f=f1_score(yte,pred,zero_division=0);net=tp*.35*4800-(tp+fp)*500;rows.append((round(th,2),tp,fp,fn,prec,rec,f,net))
tab=pd.DataFrame(rows,columns=['threshold','tp','fp','fn','precision','recall','f1','net_value_inr']);tab.to_csv('outputs/threshold_table.csv',index=False);best=tab.sort_values(['net_value_inr','threshold'],ascending=[False,True]).iloc[0];fbest=tab.sort_values(['f1','threshold'],ascending=[False,True]).iloc[0]
T=float(best.threshold);json.dump({'threshold':T,'net_value_inr':float(best.net_value_inr),'f1_optimal_threshold':float(fbest.threshold),'net_value_at_f1_optimal_inr':float(fbest.net_value_inr)},open('outputs/chosen_threshold.json','w'),indent=2)
base.update(smote_train_rows=len(xr),smote_train_churners=int(yr.sum()));json.dump(base,open('outputs/split_and_baseline.json','w'),indent=2)
coef=pd.DataFrame({'feature':X.columns,'coefficient':lr[-1].coef_[0]});coef.to_csv('outputs/lr_coefficients.csv',index=False)
# leakage comparison
leakX=pd.concat([X,leaks],axis=1);l1=pipe(LogisticRegression(max_iter=1000,random_state=42)).fit(Xtr,ytr);l2=pipe(LogisticRegression(max_iter=1000,random_state=42)).fit(leakX.iloc[itr],ytr);lc=[]
for name,model,xt in [('clean',l1,Xte),('with_leaks',l2,leakX.iloc[ite])]:
 cfs=np.abs(model[-1].coef_[0]);lc.append((name,roc_auc_score(yte,model.predict_proba(xt)[:,1]),cfs.max(),np.median(np.delete(cfs,cfs.argmax()))))
pd.DataFrame(lc,columns=['variant','test_auc','largest_abs_coefficient','median_abs_other_coefficients']).to_csv('outputs/leakage_model_comparison.csv',index=False)
# OOF
probs=cross_val_predict(pipe(LogisticRegression(max_iter=1000,random_state=42)),X,y,cv=StratifiedKFold(5,shuffle=True,random_state=42),method='predict_proba')[:,1];bands=np.where(probs>=T,'High',np.where(probs>=T/2,'Medium','Low'));scores=pd.DataFrame({'subscriber_id':D.subscriber_id,'churn_probability':np.round(probs,4),'risk_band':bands});scores.to_csv('outputs/churn_scores.csv',index=False)
json.dump({'oof_roc_auc':roc_auc_score(y,probs),'threshold':T,'rows_per_band':scores.risk_band.value_counts().to_dict(),'churn_rate_per_band':D.assign(risk_band=bands).groupby('risk_band').churned.mean().to_dict()},open('outputs/churn_scores_summary.json','w'),indent=2)
