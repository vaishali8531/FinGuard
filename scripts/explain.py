"""Optional SHAP explanations on a capped sample; requires a fitted final model."""
from pathlib import Path
import joblib
import pandas as pd
import matplotlib.pyplot as plt
import shap
from src.config import DATA_PATH, MODEL_PATH, rooted
from src.features.engineering import decision_time_features

data=pd.read_parquet(rooted(DATA_PATH)); model=joblib.load(rooted(MODEL_PATH))
X=decision_time_features(data.sample(min(2000,len(data)),random_state=42))
pre=model.named_steps["preprocess"]; classifier=model.named_steps["classifier"]
Xt=pre.transform(X)
if hasattr(Xt,"toarray"):
    Xt=Xt.toarray()
feature_names=pre.get_feature_names_out()
background=Xt[:min(100,len(Xt))]
explainer=shap.TreeExplainer(classifier, data=background, feature_perturbation="interventional")
values=explainer(Xt[:min(500,len(Xt))], check_additivity=False)
if values.values.ndim == 3:
    values=shap.Explanation(values=values.values[:,:,1], base_values=values.base_values[:,1],
        data=values.data, feature_names=list(feature_names))
else:
    values.feature_names=list(feature_names)
out=rooted(Path("reports/validated_run")); out.mkdir(parents=True,exist_ok=True)
shap.plots.beeswarm(values,show=False, max_display=15); plt.tight_layout(); plt.savefig(out/"shap_summary.png",dpi=160,bbox_inches="tight"); plt.close()
pd.Series(abs(values.values).mean(axis=0),index=feature_names).sort_values(ascending=False).to_csv(out/"shap_global_importance.csv",header=["mean_abs_shap"])
