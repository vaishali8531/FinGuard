from pathlib import Path
import matplotlib.pyplot as plt
from sklearn.metrics import (ConfusionMatrixDisplay, confusion_matrix, roc_curve,
    precision_recall_curve, auc, average_precision_score)

def save_curves(name, y_true, probabilities, threshold_table, outdir):
    out=Path(outdir); out.mkdir(parents=True,exist_ok=True)
    fpr,tpr,_=roc_curve(y_true,probabilities)
    fig,ax=plt.subplots(figsize=(6,5)); ax.plot(fpr,tpr,label=f"ROC-AUC {auc(fpr,tpr):.5f}"); ax.plot([0,1],[0,1],"--",color="grey")
    ax.set(xlabel="False positive rate",ylabel="True positive rate",title=f"{name}: ROC curve"); ax.legend(); fig.tight_layout(); fig.savefig(out/f"{name}_roc.png",dpi=140); plt.close(fig)
    precision,recall,_=precision_recall_curve(y_true,probabilities)
    fig,ax=plt.subplots(figsize=(6,5)); ax.plot(recall,precision,label=f"PR-AUC {average_precision_score(y_true,probabilities):.5f}")
    ax.set(xlabel="Recall",ylabel="Precision",title=f"{name}: precision-recall curve"); ax.legend(); fig.tight_layout(); fig.savefig(out/f"{name}_pr.png",dpi=140); plt.close(fig)
    table=threshold_table.copy()
    fig,ax=plt.subplots(figsize=(7,5))
    for metric in ("precision","recall","f1"): ax.plot(table.threshold,table[metric],marker=".",label=metric.title())
    ax.set(xlabel="Decision threshold",ylabel="Score",ylim=(0,1),title=f"{name}: threshold analysis"); ax.legend(); fig.tight_layout(); fig.savefig(out/f"{name}_thresholds.png",dpi=140); plt.close(fig)
    threshold=0.5
    cm=confusion_matrix(y_true,probabilities>=threshold,labels=[0,1])
    disp=ConfusionMatrixDisplay(cm,display_labels=["Legitimate","Fraud"])
    fig,ax=plt.subplots(figsize=(5,4)); disp.plot(ax=ax,colorbar=False,values_format=","); ax.set_title(f"{name}: confusion matrix at threshold {threshold:.2f}")
    fig.tight_layout(); fig.savefig(out/f"{name}_confusion_matrix.png",dpi=140); plt.close(fig)
