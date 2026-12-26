import csv
import shutil
from pathlib import Path
import random
import pandas as pd

PROJECT_ROOT=Path(__file__).resolve().parent
DATA_DIR= PROJECT_ROOT/"data"/"processed"
IMPORTANCE_DATA=PROJECT_ROOT/"importance"
ROBUSTNESS_IMPROVEMENT=PROJECT_ROOT/"improvements"/"robustness_improvement"
ROBUSTNESS_IMPROVEMENT.mkdir(parents=True, exist_ok=True)

#group AS that have a single dependance as they are weaker. 
#group italian AS with no domestic providers.
def load_data():
    lowImp_nodes=[]
    ext_prov_nodes=[]

    with open (IMPORTANCE_DATA/"focal_dependency.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["total_providers"]<=1:
                lowImp_nodes.append(int(row["asn"]))
    with open (IMPORTANCE_DATA/"focal_dependancy.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["domestic_providers"==0]:
                ext_prov_nodes.append(int(row["asn"]))



#function to obtain top K pagerank italian AS
def leaderboard(K):
    top_nodes=[]
    with open (PROJECT_ROOT/"results"/"importance"/"node_scores.cvs",encoding="utf-8") as f:
        reader=csv.reader(f)
        low=[]
        for row in reader:
            if len(top_nodes)<K:
                top_nodes.append(row)
            else:
                #compute weaker node in leaderboard
                for element in top_nodes:
                    for e in top_nodes:
                        if e["pagerank"]<element["pagerank"]:
                            low=e
                #check whether weaker node needs to be substitued
                if row["pagerank"]>low:
                    top_nodes[top_nodes.index(low)]=row
    return top_nodes
                    
            
#idea1: link together the italian AS with domestic_providers=0 and with external dependancy.
#function to create edges between isolated nodes and top K pagerank italian AS
def robust_impr(lowImp_nodes, ext_prov_nodes, K):
    #copy nodes and edges as none of them is deleted
    shutil.copy2(DATA_DIR/"nodes.cvs", ROBUSTNESS_IMPROVEMENT/"nodes.cvs")
    #edges are not deleted but need to be updated
    shutil.copy2(DATA_DIR/"edges.cvs",ROBUSTNESS_IMPROVEMENT/"edges.cvs")
    #update
    new_edges=[]
    weak_nodes=lowImp_nodes+ext_prov_nodes
    important_nodes=leaderboard(K)
    i=K
    while i>0:
        src=random.randint(0,len(weak_nodes))
        dst=random.randint(0, K)
        copy=False
        with open (DATA_DIR/"nodes.csv", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["source_asn"]==src and row["target_asn"]==dst:
                    copy=True
        if copy==False:
            new_edges.append([
                weak_nodes[],
                important_nodes[]
            ])
            i=i-1
            


def main():
    load_data()



if __name__=="__main__":
    main()