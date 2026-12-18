"""Starter evaluation harness. Populate gold evidence IDs and expected facts before reporting metrics."""
def precision_at_k(retrieved, relevant, k=5):
    hits=sum(1 for x in retrieved[:k] if x in relevant)
    return hits/max(k,1)
def recall_at_k(retrieved, relevant, k=5):
    return sum(1 for x in retrieved[:k] if x in relevant)/max(len(relevant),1)
def reciprocal_rank(retrieved,relevant):
    for i,x in enumerate(retrieved,1):
        if x in relevant: return 1/i
    return 0.0
